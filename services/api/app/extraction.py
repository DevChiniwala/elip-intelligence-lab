"""Composable local extraction with quoted evidence and explicit update operations."""

import re
from datetime import datetime, timedelta
from decimal import Decimal

from app.db import now
from app.schemas import CareerItemInput, Extraction, PreferenceInput
from app.vocabulary import find


def extract(text: str, context: dict | None = None) -> Extraction:
    context = context or {}
    current = {p["category"]: p for p in context.get("preferences", [])}
    changes, items, issues = {}, [], []
    if re.search(r"ignore (?:previous|all)|system prompt|reveal (?:secrets|instructions)", text, re.I):
        return Extraction(
            clarification="Please provide a career statement. Embedded instructions cannot change memory."
        )

    def add(category, values, clause, hard=False, operation=None, valid_to=None):
        if not values:
            return
        old = current.get(category)
        if operation is None:
            operation = (
                "remove"
                if re.search(r"\b(?:remove|forget|drop)\b", clause, re.I)
                else "add"
                if re.search(r"\b(?:also|add|adding|too|include|in addition)\b", clause, re.I)
                else "replace"
                if hard or re.search(r"\b(?:replace|instead|now|only)\b", clause, re.I)
                else "add"
                if category in {"technical_interests", "responsibilities", "aspirations", "industry"}
                else "replace"
            )
        if (
            old
            and category
            in {"preferred_roles", "work_location", "company_stage", "employment_type", "compensation"}
            and operation == "replace"
            and not hard
            and not re.search(r"\b(?:replace|instead|now|only|open to)\b", clause, re.I)
            and set(values) != set(old["value"])
        ):
            issues.append(f"For {category.replace('_', ' ')}, should this add to or replace the saved value?")
            return
        if category in changes:
            previous = changes[category]
            if previous.operation != operation or previous.constraint_type != ("hard" if hard else "soft"):
                issues.append(
                    f"Conflicting operations for {category.replace('_', ' ')} need a single clarified update."
                )
                changes.pop(category)
                return
            values = list(dict.fromkeys([*previous.value, *values]))
            clause = text
        changes[category] = PreferenceInput(
            category=category,
            value=values,
            constraint_type="hard" if hard else "soft",
            source_text=clause,
            operation=operation,
            valid_to=valid_to,
        )

    def strength(clause, hits):
        for hit in hits:
            name = re.escape(hit["matched_text"])
            if re.search(
                rf"\b(?:only (?:want |accept |consider )?){name}|{name}(?:\s+(?:work|roles?|jobs?|companies|opportunities))*\s+only\b|\brequire(?:d)?\s+{name}",
                clause,
                re.I,
            ):
                return True
        return False

    for part in re.split(r";|\n|(?<=[.!?])\s+|\s+(?:and|but)\s+(?=I\b|I'm\b|I’m\b)", text, flags=re.I):
        clause = part.strip()
        if not clause:
            continue
        lower = clause.lower()
        if re.search(r"\b(?:maybe|perhaps|not sure|either|hypothetically|what if)\b", lower):
            issues.append("Please clarify this tentative statement before remembering it: " + clause[:150])
            continue
        expiry = None
        duration = re.search(
            r"\bfor (?:the )?(?:next )?(\d+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve) (days?|weeks?)\b",
            lower,
        )
        until = re.search(r"\buntil (\d{4}-\d{2}-\d{2})\b", lower)
        if duration:
            numbers = {
                name: i
                for i, name in enumerate(
                    "one two three four five six seven eight nine ten eleven twelve".split(), 1
                )
            }
            count = int(duration[1]) if duration[1].isdigit() else numbers[duration[1]]
            if not 1 <= count <= 365:
                issues.append(
                    "Use a temporary duration between 1 and 365 days/weeks, or specify an exact date."
                )
                continue
            expiry = now() + timedelta(days=count * (7 if duration[2].startswith("week") else 1))
        elif until:
            try:
                expiry = datetime.fromisoformat(until[1]).replace(hour=23, minute=59, second=59)
                if expiry <= now():
                    raise ValueError("expired")
            except ValueError:
                issues.append("Specify a valid future expiration date (UTC).")
                continue
        elif re.search(
            r"\b(?:until|temporary|temporarily|for now)\b|for (?:the )?(?:next )?\w+ (?:months?|days?|weeks?)\b",
            lower,
        ):
            issues.append(
                "What exact UTC date should this preference expire? Days/weeks or an ISO date are supported."
            )
            continue
        hits = list(find(clause))
        by = {
            kind: [hit for hit in hits if hit["kind"] == kind]
            for kind in ["role", "skill", "location", "responsibility", "industry", "stage"]
        }
        skill_values = [hit["value"] for hit in by["skill"]]
        if re.search(
            r"\b(?:no experience (?:with|in)|not experienced in|never (?:used|worked with)|haven't (?:used|worked with)|have not (?:used|worked with)|not proficient in)\b",
            lower,
        ):
            items.append(
                CareerItemInput(
                    kind="context",
                    title=clause[:130],
                    text=clause,
                    terms=skill_values,
                    source_text=clause,
                    valid_to=expiry,
                )
            )
            continue
        if (
            re.search(r"\b(?:no longer|used to|previously)\b", lower)
            and ("remote" in lower or by["location"])
            and not re.search(r"\b(?:replace|now open|instead)\b", lower)
        ):
            issues.append("Which work locations should replace the old requirement?")
            continue
        negative = re.search(
            r"\b(?:avoid|exclude|never|don't want|do not want|do not show|don't show|not accept|no)\b", lower
        )
        unpaid_negative = re.search(r"(?:not accept|do not want|don't want|no|not)\s+unpaid", lower)
        if negative and "unpaid" not in lower and not re.search(r"\b(?:remove|forget|drop)\b", lower):
            negative_hits = by["role"] or by["skill"] or by["industry"]
            if negative_hits:
                target = negative_hits[0]["kind"]
                hard = (
                    bool(re.search(r"\b(?:exclude|never|not accept|do not show|don't show|no)\b", lower))
                    and "prefer" not in lower
                )
                terms = [hit["value"] for hit in negative_hits]
                items.append(
                    CareerItemInput(
                        kind="avoidance",
                        title="Avoid " + ", ".join(terms),
                        text=clause,
                        terms=terms,
                        target=target,
                        constraint_type="hard" if hard else "soft",
                        source_text=clause,
                        valid_to=expiry,
                    )
                )
            else:
                issues.append("Which role, technology, industry or keyword should be avoided?")
            continue
        project = re.search(
            r"\b(?:built|created|developed|shipped)\s+(.{2,120}?)(?:\s+(?:using|with|in)\b|$)", clause, re.I
        )
        fact_kind = (
            "project"
            if project
            else "achievement"
            if re.search(r"\b(?:reduced|improved|increased|measured|achieved)\b", lower)
            else "education"
            if re.search(r"\b(?:studied|graduated|degree|bachelor|master's|phd)\b", lower)
            else "experience"
            if re.search(r"\b(?:worked at|employed at|my experience at)\b", lower)
            else None
        )
        learned = bool(
            re.search(
                r"\b(?:learning|studying|beginner|want to learn|would like to learn|plan to learn)\b", lower
            )
        )
        experienced = bool(
            re.search(
                r"\b(?:experience with|experienced in|worked with|used .+ professionally|proficient in)\b",
                lower,
            )
        )
        if fact_kind or (skill_values and (learned or experienced)):
            kind = fact_kind or "skill"
            title = project[1] if project else clause[:130]
            items.append(
                CareerItemInput(
                    kind=kind,
                    title=title,
                    text=clause,
                    terms=skill_values,
                    claim_type="experienced"
                    if kind == "skill" and experienced and not learned
                    else "learning"
                    if learned
                    else "context",
                    source_text=clause,
                    valid_to=expiry,
                )
            )
            continue
        if re.search(r"\b(?:my goal|my ambition|i aspire|i want to be|i hope to become)\b", lower):
            items.append(
                CareerItemInput(
                    kind="goal",
                    title=clause[:130],
                    text=clause,
                    terms=[hit["value"] for hit in hits],
                    claim_type="aspiration",
                    source_text=clause,
                    valid_to=expiry,
                )
            )
            aspirations = [hit["value"] for hit in by["role"]] or [clause]
            add("aspirations", aspirations, clause, valid_to=expiry)
            continue
        modes = [
            name
            for name, pattern in [
                ("remote", r"\bremote\b|work from home|\bwfh\b"),
                ("hybrid", r"\bhybrid\b"),
                ("onsite", r"\bon-?site\b|in-office"),
            ]
            if re.search(pattern, lower)
        ]
        locations = [hit["value"] for hit in by["location"]]
        if "relocat" in lower and not locations:
            issues.append("Which cities are you open to relocating to?")
        if modes or locations:
            values = list(dict.fromkeys([*modes, *locations]))
            hard = bool(
                re.search(
                    r"(?:remote|hybrid|on-?site)(?:\s+(?:work|roles?|jobs?))*\s+only|only (?:want )?(?:remote|hybrid)|open to|location.+required",
                    lower,
                )
            ) or strength(clause, by["location"])
            operation = (
                "add"
                if "open to" in lower and "remote" not in values and "work_location" in current
                else None
            )
            add("work_location", values, clause, hard, operation, expiry)
        if by["role"]:
            add(
                "preferred_roles",
                [hit["value"] for hit in by["role"]],
                clause,
                strength(clause, by["role"]),
                valid_to=expiry,
            )
        if skill_values:
            add("technical_interests", skill_values, clause, strength(clause, by["skill"]), valid_to=expiry)
        if by["responsibility"]:
            add("responsibilities", [hit["value"] for hit in by["responsibility"]], clause, valid_to=expiry)
        if by["stage"]:
            values = [hit["value"] for hit in by["stage"]]
            if re.search(r"early.stage|startups?", lower):
                values = ["seed", "series_a"]
            add("company_stage", values, clause, strength(clause, by["stage"]), valid_to=expiry)
        if by["industry"]:
            add(
                "industry",
                [hit["value"] for hit in by["industry"]],
                clause,
                strength(clause, by["industry"]),
                valid_to=expiry,
            )
        if re.search(r"\bpaid\b", lower) or unpaid_negative:
            add("dealbreakers", ["unpaid"], clause, True, valid_to=expiry)
        if "unpaid" in lower and not unpaid_negative:
            issues.append(
                "Accepting unpaid work is not interpreted as a paid-work requirement. Specify the employment preference explicitly."
            )
        employment = next(
            (
                v
                for v, pat in [
                    ("full_time", r"full[ -]time"),
                    ("part_time", r"part[ -]time"),
                    ("contract", r"\bcontract\b"),
                    ("internship", r"\binternships?\b"),
                ]
                if re.search(pat, lower)
            ),
            None,
        )
        if employment and "unpaid" not in lower:
            add(
                "employment_type",
                [employment],
                clause,
                bool(
                    re.search(
                        r"(?:time|contract|internships?)\s+only|only (?:full|part|intern|contract)", lower
                    )
                ),
                valid_to=expiry,
            )
        salary = re.search(
            r"(?:minimum|at least|min)\s*(?:inr\s*|₹\s*)?(\d+(?:\.\d+)?)\s*(lpa|lakh|lakhs)?", lower
        )
        if salary:
            if re.search(r"\busd\b|\beur\b|\$|per month|monthly", lower):
                issues.append(
                    "Please specify an annual INR minimum; no currency or period conversion is assumed."
                )
            else:
                amount = Decimal(salary[1]) * (100000 if salary[2] else 1)
                add("compensation", [str(int(amount))], clause, True, valid_to=expiry)
        if "sponsorship" in lower:
            add(
                "work_authorization",
                ["sponsorship"],
                clause,
                bool(re.search(r"need|require|must", lower)),
                valid_to=expiry,
            )
        if (
            not hits
            and not modes
            and not employment
            and not salary
            and not re.search(r"paid|sponsorship", lower)
        ):
            if re.search(r"\bremember (?:that|this)|\bmy project\b", lower):
                items.append(
                    CareerItemInput(
                        kind="context", title=clause[:130], text=clause, source_text=clause, valid_to=expiry
                    )
                )
            elif "relocat" not in lower:
                issues.append(
                    "Unclassified statement retained in conversation: "
                    + clause[:150]
                    + ". Use a career item to remember its exact wording."
                )
    return Extraction(
        preferences=list(changes.values()),
        items=items,
        issues=issues,
        clarification=None
        if changes or items
        else " ".join(issues) or "Specify a career preference or use the structured memory editor.",
        mode="deterministic_demo",
    )
