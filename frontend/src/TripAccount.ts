import { createContext } from "react";

export type AfterLogin = (email: string) => void;
export type SignIn = (afterLogin?: AfterLogin) => void;

export const TripAccount = createContext<{
  email?: string | null;
  signIn: SignIn;
  saved?: string;
  markSaved: (version?: string) => void;
}>({ signIn: () => {}, markSaved: () => {} });
