export const DATA_MODE: "static" | "api" = process.env.NEXT_PUBLIC_DATA_MODE?.trim() === "api" ? "api" : "static";
