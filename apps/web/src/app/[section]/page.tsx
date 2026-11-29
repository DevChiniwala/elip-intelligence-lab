import { notFound } from "next/navigation";
import { Workbench } from "@/components/workbench";
export default async function Page({
  params,
}: {
  params: Promise<{ section: string }>;
}) {
  const { section } = await params;
  if (
    ![
      "memory",
      "chat",
      "resume",
      "matches",
      "applications",
      "insights",
      "evaluations",
      "settings",
    ].includes(section)
  )
    notFound();
  return <Workbench section={section} />;
}
