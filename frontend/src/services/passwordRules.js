export const passwordHint = "Use 8–128 characters with at least one uppercase letter, one number, and one special character (such as ! or #).";
export const newPasswordPattern = String.raw`(?=[\s\S]*\p{Lu})(?=[\s\S]*\p{Nd})(?=[\s\S]*[\p{P}\p{S}])[\s\S]{8,128}`;
