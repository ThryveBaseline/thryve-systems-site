import { defineCollection, z } from "astro:content";
import { glob } from "astro/loaders";

const blog = defineCollection({
  loader: glob({ pattern: "**/*.md", base: "./src/content/blog" }),
  schema: z.object({
    title: z.string(),
    originalTitle: z.string().optional(),
    description: z.string(),
    publishedAt: z.string(),
    updatedAt: z.string(),
    author: z.string(),
    tags: z.array(z.string()),
    archived: z.boolean().optional(),
  }),
});

const pages = defineCollection({
  loader: glob({ pattern: "**/*.md", base: "./src/content/pages" }),
  schema: z.object({
    title: z.string(),
    description: z.string(),
    publishedAt: z.string().optional(),
    author: z.string().optional(),
    notice: z.string().optional(),
    emptySource: z.boolean().optional(),
  }),
});

const legal = defineCollection({
  loader: glob({ pattern: "**/*.md", base: "./src/content/legal" }),
  schema: z.object({
    title: z.string(),
    description: z.string(),
  }),
});

export const collections = { blog, pages, legal };
