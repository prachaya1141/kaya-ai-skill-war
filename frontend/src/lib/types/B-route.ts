// type ของเลน B-route
export interface DemoStep { key: string; label: string; ok: boolean; detail: string; fix: string; ms: number }
export interface DemoLink { username: string; role: string; label: string; url: string }
export interface DemoPrepare { ok: boolean; steps: DemoStep[]; links: DemoLink[]; date: string; ms: number }
