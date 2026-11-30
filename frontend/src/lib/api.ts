export class ApiError extends Error {
  status: number; detail: string;
  constructor(status: number, detail: string) { super(detail); this.status = status; this.detail = detail; }
}
const KEY = "khaya_token";
export const getToken = () => sessionStorage.getItem(KEY);
export const setToken = (t: string | null) => (t ? sessionStorage.setItem(KEY, t) : sessionStorage.removeItem(KEY));

async function req<T>(method: string, path: string, body?: unknown, form?: FormData): Promise<T> {
  const headers: Record<string, string> = {};
  const t = getToken();
  if (t) headers.Authorization = `Bearer ${t}`;
  let payload: BodyInit | undefined;
  if (form) payload = form;
  else if (body !== undefined) { headers["Content-Type"] = "application/json"; payload = JSON.stringify(body); }
  let res: Response;
  const long = /\/(admin\/(reset|replan|demo)|analyze)/.test(path) || !!form;
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), long ? 120000 : 30000);
  try { res = await fetch(path, { method, headers, body: payload, signal: ctl.signal }); }
  catch (e) {
    clearTimeout(timer);
    if ((e as Error)?.name === "AbortError") throw new ApiError(0, "เซิร์ฟเวอร์ตอบช้า กรุณาลองใหม่");
    throw new ApiError(0, "เชื่อมต่อเซิร์ฟเวอร์ไม่ได้ ตรวจอินเทอร์เน็ตแล้วลองใหม่");
  }
  clearTimeout(timer);
  const text = await res.text();
  let json: any = null;
  try { json = text ? JSON.parse(text) : null; } catch { /* not json */ }
  if (!res.ok) {
    const d = json?.detail;
    throw new ApiError(res.status, typeof d === "string" ? d : `เกิดข้อผิดพลาด (${res.status}) ลองใหม่อีกครั้ง`);
  }
  return json as T;
}
export const api = {
  get: <T>(p: string) => req<T>("GET", p),
  post: <T>(p: string, b?: unknown) => req<T>("POST", p, b ?? {}),
  put: <T>(p: string, b?: unknown) => req<T>("PUT", p, b ?? {}),
  upload: <T>(p: string, f: FormData) => req<T>("POST", p, undefined, f),
};
