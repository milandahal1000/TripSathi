export const passwordHint =
  "Use 8–128 characters with an uppercase letter, a lowercase letter, a number and a special character.";

// Match the Unicode letter, decimal digit, punctuation and symbol categories in auth.py.
export const newPasswordRules = {
  minLength: 8,
  pattern: String.raw`(?=.*\p{Lu})(?=.*\p{Ll})(?=.*\p{Nd})(?=.*[\p{P}\p{S}]).{8,128}`,
  title: passwordHint,
  "aria-describedby": "password-hint",
};
