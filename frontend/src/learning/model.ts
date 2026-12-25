import { call } from "../services/api";
export type Step = {
  type: string;
  minWords?: number;
  q: string;
  answers?: string[];
  starter?: string;
  expected?: string;
  debug?: boolean;
  skill?: string;
};
export type Lesson = {
  id: string;
  name: string;
  level: number;
  body: string;
  example: string;
  project?: boolean;
  steps: Step[];
};
export type Course = {
  id: string;
  title: string;
  description: string;
  levels: string[];
  units?: string[];
  starts: number[];
  lessons: Lesson[];
  quiz: Step[];
  words?: string[];
};
export type Progress = {
  step: number;
  errors: number;
  responses?: Record<number, string>;
  done?: boolean;
  perfect?: boolean;
  draft?: string;
};
export type Profile = {
  notify?: boolean;
  enrolled: Record<string, number>;
  active: string;
  progress: Record<string, Progress>;
  xp: number;
  challengeXP: number;
  next: number | null;
  threshold: number;
  rank: string;
  badges: number[];
  achievements: string[];
  streak: number;
  longest: number;
  days: Record<string, number>;
  today: string;
  goal: number;
  runner: boolean;
  reviews: Record<string, { due: string; box: number }>;
  tests: Record<
    string,
    {
      level: number;
      score: number;
      sections: Record<string, number>;
      known: string[];
      practice: string[];
    }
  >;
};
export type Result = {
  ok?: boolean;
  earned?: number;
  reply?: string;
  output?: string;
  state?: Profile;
};
export type Action = (
  action: string,
  params?: Record<string, unknown>,
) => Promise<Result | undefined>;
export const courses = (lang = "ru") =>
  call<Course[]>("GET", "/v1/learning/courses?lang=" + lang);
export const profile = () => call<Profile>("GET", "/v1/learning/me");
export const send = (data: unknown) =>
  call<Result>("POST", "/v1/learning/action", data);
export function route(c: Course, p: Profile) {
  const start = c.starts[(p.enrolled[c.id] || 1) - 1];
  const all = c.lessons.slice(0, -1);
  return [...all.slice(start), ...all.slice(0, start), c.lessons.at(-1)!];
}
export const nextLesson = (c: Course, p: Profile) =>
  route(c, p).find((l) => !p.progress[l.id]?.done);
export const complete = (c: Course, p?: Profile) =>
  c.lessons.filter((l) => p?.progress[l.id]?.done).length;
