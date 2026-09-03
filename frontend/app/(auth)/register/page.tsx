"use client";

import Link from "next/link";
import { FcGoogle } from "react-icons/fc";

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

import { User, Mail, Lock } from "lucide-react";

export default function RegisterPage() {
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
          <CardTitle className="text-2xl">Create Account</CardTitle>

          <CardDescription>
            Join Wardly and organize your wardrobe with AI.
          </CardDescription>
        </div>
      </CardHeader>

      <CardContent className="space-y-6">
        <Button variant="outline" className="w-full gap-3">
          <FcGoogle className="size-5" />
          Continue with Google
        </Button>

        <div className="flex items-center gap-4">
          <Separator className="flex-1" />
          <span className="text-xs text-muted-foreground">OR</span>
          <Separator className="flex-1" />
        </div>

        <form className="space-y-5">
          <div className="space-y-2">
            <Label>Full Name</Label>

            <div className="relative">
              <User className="absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" />

              <Input className="pl-10" placeholder="John Doe" />
            </div>
          </div>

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

          <div className="space-y-2">
            <Label>Password</Label>

            <div className="relative">
              <Lock className="absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" />

              <Input className="pl-10" placeholder="••••••••" type="password" />
            </div>
          </div>

          <div className="space-y-2">
            <Label>Confirm Password</Label>

            <div className="relative">
              <Lock className="absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" />

              <Input className="pl-10" placeholder="••••••••" type="password" />
            </div>
          </div>

          <Button className="w-full">Create Account</Button>
        </form>

        <p className="text-center text-sm text-muted-foreground">
          Already have an account?{" "}
          <Link
            href="/login"
            className="font-medium text-primary hover:underline"
          >
            Sign In
          </Link>
        </p>
      </CardContent>
    </Card>
  );
}
