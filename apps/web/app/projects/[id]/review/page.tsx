import Link from "next/link";
import { ReviewClient } from "@/app/components/ReviewClient";

export default async function ReviewPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return (
    <div>
      <div className="tabs">
        <Link href={`/projects/${id}`}>Dashboard</Link>
        <Link href={`/projects/${id}/review`} className="active">
          Review
        </Link>
        <Link href={`/projects/${id}/estimate`}>Estimate</Link>
      </div>
      <ReviewClient projectId={id} />
    </div>
  );
}
