export const site = {
  name: "Thryve Systems",
  title: "Thryve Systems",
  description:
    "Chris Ellington on going from 271 to 183 pounds on a prescribed GLP-1, almost 90 pounds, and the hydration and digestion questions that came with it.",
  url: "https://thryve-systems.com",
  email: "hello@thryve-systems.com",
  locale: "en_US",
};

/**
 * Newsletter embed.
 * Leave this as an empty string to use the built-in placeholder form. Nothing is sent.
 * Paste a Kit or beehiiv embed snippet here to replace that form on every page that uses it.
 */
export const newsletterEmbed = "";

/**
 * Instagram and Facebook URLs below are unconfirmed placeholders.
 * Leave this false to show TikTok only. Set it true after those profiles are real.
 */
export const showUnconfirmedSocials = false;

export const socials = [
  {
    name: "TikTok",
    href: "https://www.tiktok.com/@thryvesystems",
    handle: "@thryvesystems",
    confirmed: true,
  },
  {
    name: "Instagram",
    href: "https://www.instagram.com/thryvesystems",
    handle: "@thryvesystems",
    confirmed: false,
  },
  {
    name: "Facebook",
    href: "https://www.facebook.com/thryvesystems",
    handle: "Thryve Systems",
    confirmed: false,
  },
] as const;

export const visibleSocials = socials.filter((item) => item.confirmed || showUnconfirmedSocials);

export const nav = [
  { href: "/blogs/learn", label: "Writing" },
  { href: "/pages/our-story", label: "About" },
  { href: "/trackers", label: "Trackers" },
  { href: "/archive", label: "Archive" },
  { href: "/contact", label: "Contact" },
] as const;

export const disclaimer =
  "Not medical advice. GLP-1 medications are prescriptions. Talk with your doctor before you change your medication, what you eat, or any supplement.";
