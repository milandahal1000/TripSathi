import { createContext } from "react";

export const TripAccount = createContext<{
  email?: string | null;
  signIn: () => void;
  saved?: string;
  markSaved: (version?: string) => void;
}>({ signIn: () => {}, markSaved: () => {} });
