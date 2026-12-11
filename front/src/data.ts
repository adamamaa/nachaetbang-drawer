import raw from "./data/real.json";

export type Item = {
  id: number;
  saved_on: string;
  text: string;
  urls: string[];
};
export type Place = {
  id: number;
  saved_on: string;
  place_name: string;
  text: string;
  days_old: number;
  forgotten_3weeks: boolean;
  duplicate_count: number;
};
export type Sched = {
  id: number;
  text: string;
  date: string;
  d_day: number;
  status: string;
};

type Real = {
  rawLines: string[];
  parse: {
    file_hash: string;
    base_date: string;
    total_count: number;
    items: Item[];
  };
  judge: {
    base_date: string;
    summary: {
      total: number;
      places_count: number;
      schedules_count: number;
      others_count: number;
      past_count: number;
      urgent_7days_count: number;
      forgotten_places_count: number;
      needs_check_count: number;
    };
    urgent_7days: Sched[];
    upcoming_schedules: Sched[];
    past_schedules: Sched[];
    places: Place[];
    forgotten_places: Place[];
    revisit_saturday: string;
    needs_check: { id: number; text: string; reason: string }[];
  };
  calendar: { ics_content: string };
  events: { title: string; date: string; start_time?: string }[];
  tools: { name: string; title: string; description: string }[];
};

/** sample_nachaetbang.txt를 실제 서버 코드로 처리해 얻은 결과 */
export const REAL = raw as unknown as Real;

export const itemById = (id: number) =>
  REAL.parse.items.find((i) => i.id === id)!;

const DAY = 86400000;
const toUtc = (iso: string) => {
  const [y, m, d] = iso.split("-").map(Number);
  return Date.UTC(y, m - 1, d);
};
export const daysBetween = (fromIso: string, toIso: string) =>
  Math.round((toUtc(toIso) - toUtc(fromIso)) / DAY);

const WEEK = ["일", "월", "화", "수", "목", "금", "토"];
export const weekdayOf = (iso: string) =>
  WEEK[new Date(toUtc(iso)).getUTCDay()];
export const md = (iso: string) => {
  const [, m, d] = iso.split("-").map(Number);
  return `${m}/${d}`;
};
export const mdKo = (iso: string) => {
  const [, m, d] = iso.split("-").map(Number);
  return `${m}월 ${d}일`;
};
