// Guided story per city (by slug). A city without a story simply has no
// "Entender el mapa" button.
import type { StoryStep } from '../lib/story'
import { story as madrid } from './madrid'

export const STORIES: Record<string, StoryStep[]> = { madrid }
