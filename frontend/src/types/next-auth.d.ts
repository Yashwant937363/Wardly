import "next-auth";
import "next-auth/jwt";
import { User } from "./user";

declare module "next-auth" {
  interface Account {
    backendAccessToken?: string;
    backendUser?: User;
  }

  interface Session {
    backendAccessToken?: string;
    backendUser?: User;
  }
}

declare module "next-auth/jwt" {
  interface JWT {
    backendAccessToken?: string;
    backendUser?: User;
  }
}
