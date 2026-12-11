import manifestData from "../../production/manifest.json";

export type Shot = {
  id: string; seq: string; number: number; assets: string[]; title: string; dur: number; start_s: number; frames: number;
  context: string; angle: string; move: string; pos: string; start: string; end: string; primary: string; secondary: string;
  face: string; env: string; light: string; transition_in: string; transition_out: string; clip: string; clip_bytes: number;
  audio: { ambience: string; sfx: string[] }; stills: string[];
  qc?: { mean_motion: number; max_motion: number; static_frames: number; spikes: number; status: string } | null;
};
export type Sequence = {
  id: string; fa: string; en: string; shots: string[]; frames: number; duration: number; file: string; bytes: number; poster: string;
};
export type Asset = {
  order: number; slug: string; file: string; title_fa: string; title_en: string; chapter: string; repo_size: number[]; declared_original: number[];
  repo_bytes: number; sha256: string; zip_identical: boolean; palette: string[]; mean_luma: number; light_from: string; aspect: number;
  roles: string; characters: string; composition: string; narrative: string; animation: string; continuity: string; shots: string[];
  description: string; tags: string[]; text_on_image: string | null;
};
export type Manifest = {
  generated: string; master: { file: string; bytes: number; duration: number; width: number; height: number; fps: number; codec: string };
  sequences: Sequence[]; shots: Shot[]; assets: Asset[]; stems: { kind: string; file: string; bytes: number }[];
  qc: {
    files?: { id: string; decoded_frames: number; expected_frames: number; fps: number; size: number[]; duplicated_frames: number; decode_ok: boolean; hard_cut_frames: number[] }[];
    master?: { frames: number; duration: number; decode_ok: boolean };
    acceptance?: Record<string, unknown>;
  };
};

const manifest = manifestData as unknown as Manifest;

export function getManifest(): Manifest {
  return manifest;
}

export const fmtDur = (s: number) => `${Math.floor(s / 60)}:${String(Math.round(s % 60)).padStart(2, "0")}`;
export const fmtMB = (b: number) => `${(b / 1048576).toFixed(1)} MB`;
export const fa = (n: number | string) => String(n).replace(/\d/g, (d) => "۰۱۲۳۴۵۶۷۸۹"[+d]);
