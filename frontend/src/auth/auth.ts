import NextAuth from "next-auth";

import Google from "next-auth/providers/google";
import axios from "axios";
import { use } from "react";

const AUTH_GOOGLE_ID = process.env.AUTH_GOOGLE_ID ?? "";
const AUTH_GOOGLE_SECRET = process.env.AUTH_GOOGLE_SECRET ?? "";

const SERVER_URL = process.env.SERVER_URL;

export const { handlers, signIn, signOut, auth } = NextAuth({
  providers: [
    Google({
      clientId: AUTH_GOOGLE_ID,
      clientSecret: AUTH_GOOGLE_SECRET,
    }),
  ],
  pages: {
    signIn: "/login",
  },
  callbacks: {
    signIn: async ({ account }) => {
      const errorRoute =
        "/login?title=Something%20Went%20Wrong&message=Please%20try%20again%20after%20some%20time";
      if (!(account?.provider == "google" && account?.id_token)) {
        return errorRoute;
      }

      try {
        console.log(SERVER_URL);
        const response = await axios.post(SERVER_URL + "/api/auth/google", {
          id_token: account.id_token,
        });
        account.backendAccessToken = response.data.access_token;
        account.backendUser = response.data.user;
        console.log(response);
      } catch (e) {
        console.log("Something went wrong", e);
        return errorRoute;
      }

      return true;
    },
    jwt: async ({ token, account }) => {
      if (account?.backendAccessToken) {
        token.backendAccessToken = account.backendAccessToken;
        token.backendUser = account.backendUser;
      }

      return token;
    },
    session: async ({ session, token }) => {
      session.backendAccessToken = token.backendAccessToken;
      session.backendUser = token.backendUser;
      return session;
    },
  },
});
