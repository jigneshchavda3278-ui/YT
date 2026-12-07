export type Mood = "day" | "dusk" | "night" | "battle" | "fire" | "dawn";

export type CharacterName =
  | "bhasmasur"
  | "shiv"
  | "vishnu"
  | "mohini"
  | "brahmachari";

export type Expression =
  | "neutral"
  | "happy"
  | "angry"
  | "sad"
  | "shocked"
  | "fierce"
  | "confident";

export interface SceneCharacter {
  name: CharacterName;
  pose: string;
  expression: Expression;
  glow: boolean;
  side: "left" | "center" | "right";
}

export interface WordTiming {
  word: string;
  start: number;
  end: number;
}

export interface TitleCardData {
  title: string;
  subtitle: string;
}

export interface SceneData {
  id: string;
  phase: string;
  narration: string;
  title_card: TitleCardData | null;
  location_label: string;
  characters: SceneCharacter[];
  prop: string;
  background_mood: Mood;
  highlight_words: string[];
  camera: "zoom_in" | "zoom_out" | "pan_up" | "pan_left" | "pan_right";
  sfx: string;
  strings: boolean;
  duration: number;
  duration_frames?: number;
  audio_file?: string;
  audio_duration?: number;
  word_timings?: WordTiming[];
  status: string;
}

export interface ManifestData {
  topic: string;
  slug: string;
  mode: string;
  aspect: string;
  width: number;
  height: number;
  fps: number;
  tone: string;
  voice: string;
  total_duration?: number;
  total_frames?: number;
  scenes: SceneData[];
}
