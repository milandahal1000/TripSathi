import { createContext } from "react";

export type AfterLogin = () => void;
export type SignIn = (afterLogin?: AfterLogin) => void;

export const TripAccount = createContext<{
  email?: string | null;
  signIn: SignIn;
}>({ signIn: () => {} });
