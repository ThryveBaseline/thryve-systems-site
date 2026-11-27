import { getCollection, type CollectionEntry } from "astro:content";

export const PAGE_SIZE = 9;

export type Post = CollectionEntry<"blog">;

export function tagSlug(tag: string) {
  return tag
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/(^-|-$)/g, "");
}

export function formatDate(iso: string) {
  if (!iso) return "";
  return new Intl.DateTimeFormat("en-US", {
    month: "long",
    day: "numeric",
    year: "numeric",
    timeZone: "America/New_York",
  }).format(new Date(iso));
}

export function readingMinutes(body: string | undefined) {
  const words = (body ?? "").trim().split(/\s+/).filter(Boolean).length;
  return Math.max(1, Math.round(words / 220));
}

export async function allPosts() {
  const posts = await getCollection("blog");
  return posts.sort((a, b) => b.data.publishedAt.localeCompare(a.data.publishedAt));
}

export function allTags(posts: Post[]) {
  const counts = new Map<string, number>();
  for (const post of posts) {
    for (const tag of post.data.tags) {
      counts.set(tag, (counts.get(tag) ?? 0) + 1);
    }
  }
  return [...counts.entries()].sort((a, b) => a[0].localeCompare(b[0]));
}

export function postsForTag(posts: Post[], slug: string) {
  return posts.filter((post) => post.data.tags.some((tag) => tagSlug(tag) === slug));
}

export function pageCount(total: number) {
  return Math.max(1, Math.ceil(total / PAGE_SIZE));
}

export function slicePage<T>(items: T[], page: number) {
  const total = pageCount(items.length);
  const current = Math.min(Math.max(page, 1), total);
  const start = (current - 1) * PAGE_SIZE;
  return {
    items: items.slice(start, start + PAGE_SIZE),
    current,
    total,
  };
}

export function pageHref(base: string, page: number) {
  if (page <= 1) return base;
  return `${base}/page/${page}`;
}

export function relatedPosts(posts: Post[], current: Post, limit = 3) {
  const tags = new Set(current.data.tags);
  const scored = posts
    .filter((post) => post.id !== current.id)
    .map((post) => ({
      post,
      score: post.data.tags.filter((tag) => tags.has(tag)).length,
    }))
    .sort((a, b) => b.score - a.score || b.post.data.publishedAt.localeCompare(a.post.data.publishedAt));

  const picked = scored.filter((item) => item.score > 0).slice(0, limit);
  if (picked.length < limit) {
    for (const item of scored) {
      if (picked.length >= limit) break;
      if (!picked.some((existing) => existing.post.id === item.post.id)) picked.push(item);
    }
  }
  return picked.map((item) => item.post);
}
