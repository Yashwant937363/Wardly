"use client";

import { Suspense, useEffect } from "react";
import Link from "next/link";
import { FcGoogle } from "react-icons/fc";
import { Mail } from "lucide-react";
import { useRouter, useSearchParams } from "next/navigation";

import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Separator } from "@/components/ui/separator";
import { signInWithGoogle } from "@/src/auth/actions";
import { notify } from "@/src/lib/notify";

function LoginContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const title = searchParams.get("title");
  const message = searchParams.get("message");

  useEffect(() => {
    if (title && message) {
      notify("error", title, message);
    }
    router.replace(window.location.pathname);
  }, [title, message, router]);

  return (
    <Card className="border-border/60 bg-card/80 backdrop-blur-xl max-w-md w-full sm:p-4 shadow-2xl">
      <CardHeader className="space-y-3 text-center">
        <div>
          <h1 className="text-4xl font-heading font-bold">Wardly</h1>
          <p className="mt-2 text-muted-foreground">
            Your AI Fashion Assistant
          </p>
        </div>

        <div>
          <CardTitle className="text-2xl">Welcome Back</CardTitle>
          <CardDescription>
            Sign in to continue your wardrobe journey.
          </CardDescription>
        </div>
      </CardHeader>

      <CardContent className="space-y-6">
        <form action={signInWithGoogle}>
          <Button className="w-full gap-3" variant="outline" type="submit">
            <FcGoogle className="size-5" />
            Continue with Google
          </Button>
        </form>

        <div className="flex items-center gap-4">
          <Separator className="flex-1" />
          <span className="text-xs text-muted-foreground">OR</span>
          <Separator className="flex-1" />
        </div>

        <form className="space-y-5">
          <div className="space-y-2">
            <Label>Email</Label>

            <div className="relative">
              <Mail className="absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" />
              <Input
                className="pl-10"
                placeholder="john@example.com"
                type="email"
              />
            </div>
          </div>
          <Button className="w-full">Sign In</Button>
        </form>

        <p className="text-center text-sm text-muted-foreground">
          Don't have an account?{" "}
          <Link
            href="/register"
            className="font-medium text-primary hover:underline"
          >
            Sign Up
          </Link>
        </p>
      </CardContent>
    </Card>
  );
}

export default function LoginForm() {
  return (
    <Suspense fallback={<div className="text-center p-4">Loading...</div>}>
      <LoginContent />
    </Suspense>
  );
}
