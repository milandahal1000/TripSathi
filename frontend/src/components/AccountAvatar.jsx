export default function AccountAvatar({ name }) {
  const initials = name.trim().split(/\s+/).slice(0, 2).map((word) => word[0]).join("");
  return <span className="account-avatar" aria-hidden="true">{initials.toUpperCase()}</span>;
}
