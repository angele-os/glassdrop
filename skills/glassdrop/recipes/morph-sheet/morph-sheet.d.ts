import type { Handle } from '../../lib/types';

export interface MorphSheetOptions { trigger?: string; card?: string; close?: string; name?: string }
export function mount(host: HTMLElement, options?: MorphSheetOptions): Handle & { open(id: string, trigger?: HTMLElement): Promise<void>; close(): void };
