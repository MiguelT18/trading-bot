// Une clases de Tailwind; lo usan los componentes de shadcn/ui.
import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export const cn = (...clases: ClassValue[]) => twMerge(clsx(clases));
