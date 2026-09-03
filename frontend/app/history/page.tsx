import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { ArrowLeft, History, MessageSquare } from "lucide-react";

export default function HistoryPage() {
  return (
    <div className="min-h-screen w-full max-w-4xl mx-auto py-8 px-4 flex flex-col gap-6">
      <header className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <Button variant="ghost" size="icon">
            <Link href="/home" aria-label="Back to Home">
              <ArrowLeft className="w-5 h-5" />
            </Link>
          </Button>
          <div>
            <h1 className="text-2xl font-bold font-heading flex items-center gap-2">
              <History className="w-6 h-6 text-primary" />
              Recent Chat History
            </h1>
            <p className="text-sm text-muted-foreground">
              Review your past AI styling sessions and fashion advice.
            </p>
          </div>
        </div>
      </header>

      <main className="grid gap-4">
        <Card className="p-6 text-center border-dashed">
          <CardHeader>
            <CardTitle className="flex justify-center mb-2">
              <MessageSquare className="w-10 h-10 text-muted-foreground" />
            </CardTitle>
            <CardDescription className="text-base">
              No recent chat history found. Start a new session on the home page!
            </CardDescription>
          </CardHeader>
          <CardContent>
            <Link href="/home">
              <Button variant="outline">Go to Home</Button>
            </Link>
          </CardContent>
        </Card>
      </main>
    </div>
  );
}
