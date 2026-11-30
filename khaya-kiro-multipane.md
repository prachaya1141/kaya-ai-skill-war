# Khaya — ชุด 3: Kiro หลายเลนพร้อมกัน แยกด้วย git worktree (2 เครื่อง × 4 เลน + hub)

ฉบับวันแข่ง 30 พ.ย. 2569 (AI Skill Wars for Developer · BITEC) เริ่มจาก prompt ทั้งหมด ไม่ใช้โค้ดซ้อมเดิม
ไฟล์ที่ใช้คู่กัน: `khaya-starter-pack-C-multipane.zip` (steering, ไฟล์งาน, สคริปต์ ไม่มีโค้ดแอป ไม่มี .git)
เครื่องเดียว: ใช้ `../ชุด-4-multipane-เครื่องเดียว/khaya-kiro-single-laptop.md` (zip เดียวกัน)

## กติกาการแข่งที่แผนนี้ยึด

| กติกา | แผนนี้ทำอย่างไร |
|---|---|
| เขียนโค้ด 09:45–14:00 ส่ง repo + Kiro log + วิดีโอสำรอง + สไลด์ภายใน 14:00 | 4 รอบ (W1–W4) หยุดเพิ่มฟีเจอร์ 12:50 · 13:20–13:50 ทำของส่ง |
| commit แรกของ repo ต้องหลัง 09:45 ไม่งั้นตัดสิทธิ์ | สร้าง repo หลัง 10:00 เท่านั้น zip ไม่มี .git ห้ามคัดลอก .git จากที่ไหน |
| ห้าม Fabricated Outcome Data (ผล AI ที่กำหนดไว้ก่อน, output hardcode) | steering ห้าม seed ผล AI, mock ใช้ได้เฉพาะสคริปต์ทดสอบ, AI ใช้ไม่ได้ → กรอกเอง, ข้อมูลสาธิตมีป้าย |
| ส่ง Kiro Activity Log (JSON) | เขียนโค้ดผ่าน Kiro เท่านั้น · `scripts\kiro-log.ps1` เก็บ session ของทุก worktree · ถามผู้จัดวิธี export ตอน 09:45 |
| 25% AI Integration Depth (orchestration จริง ไม่ใช่เรียกครั้งเดียว) | AI pipeline 2 จุด: แจ้งรับ และสั่งงานผู้จัดรถ (classify → retrieve → generate) + แผง "AI ทำงานอย่างไร" + หน้า AI |
| 30% รันได้จริงตลอด 10 นาที ครบ end-to-end | ปิดเส้นทางเดโมใน W3, สคริปต์ e2e_demo, ความทนทาน, ปุ่มเตรียมเดโม |
| โจทย์ขยายหน้างาน | `docs/extra-requirement.md` + เลน B-admin รับใน W3 |
| พิตช์ 7 นาที + Q&A 2 นาที, สไลด์ ≤ 8 หน้า, วิดีโอสำรอง ≤ 3 นาที | W4: B-dash เขียนพิตช์และโครงสไลด์, B-route เขียนลำดับถ่ายวิดีโอ |
| Kiro credential $400/ทีม แจก 09:45 | เข้าสู่ระบบทั้งสองเครื่องทันที ตรวจยอด 11:00 และ 12:30 |

## เลนและงานแต่ละรอบ

| เลน | W1 โครง (10:10–10:50) | W2 ฟีเจอร์หลัก (10:57–11:45) | W3 ปิดเดโม (11:52–12:40) | W4 แก้บั๊ก + ของส่ง (12:50–13:20) |
|---|---|---|---|---|
| A-core | backend กลาง + seed (ไม่มีผล AI) + stub | คนขับรับของ (API) | สคริปต์เดโมครบเส้นทาง + ทนทาน 10 นาที | e2e + บั๊ก |
| A-ui | frontend กลาง + หน้าว่างทุกหน้า | QrConfirm + NavPage | หน้าคนขับรับของ | บั๊กหน้าจอ + ไม่มีเน็ตก็ไม่พัง |
| A-ai | provider / vision / jobs | **AI pipeline แจ้งรับ** + API + trace | สอน AI ด้วยตัวอย่างที่คนยืนยัน + พร้อมเดโม | AI จริงพร้อมเดโม |
| A-flow | สูตรคำนวณคำขอ + เทสต์ล่วงหน้า | แจ้งรับด้วยรูป + **AiTrace** | หน้า AI ของผู้ดูแล | เดินฝั่งสมาชิก + บั๊ก |
| B-route | planner | dispatch | ข้อมูลสาธิต (มีป้าย) + **ปุ่มเตรียมเดโม** | เตรียมเดโมผ่าน + ลำดับวิดีโอ |
| B-dash | parse_rules + สูตรแดชบอร์ด | แดชบอร์ดจัดรถ | **AI pipeline สั่งงาน** + ภาพรวม + FinanceCard | สคริปต์พิตช์ + โครงสไลด์ |
| B-drop | สูตรของบนรถ + เงิน | ส่งโรงงาน + รับเงิน (API) | หน้าคนขับส่งของ + พอร์ทัลคู่ค้า | รันทุกเทสต์ + รายงาน |
| B-admin | ข้อมูลอ้างอิง + เทสต์ล่วงหน้า | **knowledge.py (ขั้น retrieve)** | **โจทย์เพิ่มหน้างาน** | README |

ตัดออกจากแผนเดิม (เวลาไม่พอ และคะแนนน้อย): สั่งงานด้วยเสียง, ตัวเลขความแม่นของ AI, AI ช่วยตรวจถุง, การ์ดผลกระทบ, กระดานราคา, CSV, หน้าตั้งค่า
router และหน้าเว็บของสิ่งที่ตัด ลงทะเบียนไว้แล้วแต่ว่าง ใช้รองรับโจทย์เพิ่มได้ทันทีโดยไม่ต้องแก้ main.py หรือ App.tsx

## ภาพบนจอ (แต่ละเครื่อง)

```
┌──────────┬──────────────┬──────────────┐
│          │  เลน 1 :8091  │  เลน 3 :8093  │      เครื่อง A: A-core, A-ui, A-ai (AI จริง), A-flow
│   HUB    ├──────────────┼──────────────┤      เครื่อง B: B-route, B-dash, B-drop, B-admin
│ main     │  เลน 2 :8092  │  เลน 4 :8094  │      hub = รวมงาน + แอปเดโม :8088
└──────────┴──────────────┴──────────────┘
```

## ลำดับเวลาวันแข่ง

| เวลา | เครื่อง A | เครื่อง B |
|---|---|---|
| 09:00–09:30 | ลงทะเบียน · เปิด Docker, Ollama (`ollama run gemma4:12b` ค้างไว้), Windows Terminal | ลงทะเบียน · เปิด Docker |
| 09:45–10:00 | ฟังโจทย์ + โจทย์เพิ่ม · รับ Kiro credential → `kiro-cli login` → `kiro-cli whoami` · **ถามผู้จัดวิธี export Kiro Activity Log** · จดโจทย์เพิ่ม | รับ credential เข้าสู่ระบบ · ถามว่าใช้ credential เดียวสองเครื่องพร้อมกันได้ไหม |
| 10:00–10:10 | W0: สร้าง repo, แตก zip, ใส่รูปทดสอบ, กรอก `docs/extra-requirement.md`, commit แรก, push · hub ทำโครงเครื่องมือ | clone · `lanes.ps1 -Machine B` · `panes.ps1 -Wave W1` (เริ่มทันที) |
| 10:10–10:50 | `lanes.ps1 -Machine A` · `panes.ps1 -Wave W1` | W1 |
| 10:50–10:57 | รวมงาน: `merge.ps1` → (ทั้งสองเครื่อง push แล้ว) `sync.ps1` → อ่าน hash ให้กัน | เหมือนกัน |
| 10:57–11:45 | `panes.ps1 -Wave W2` · 11:00 ตรวจยอดเครดิต | W2 |
| 11:45–11:52 | รวมงาน · ตรวจ: แนบรูปเห็น AI 3 ขั้น → หมุดใหม่บน /admin/dispatch ไม่รีเฟรช | รวมงาน |
| 11:52–12:40 | `panes.ps1 -Wave W3` · 12:30 ตรวจยอดเครดิต | W3 (B-admin ทำโจทย์เพิ่ม) |
| 12:40–12:50 | รวมงาน · เดินเดโมครบเส้นทาง 4 แท็บบน hub | รวมงาน |
| 12:50–13:20 | `panes.ps1 -Wave W4` **หยุดเพิ่มฟีเจอร์** | W4 (พิตช์ วิดีโอ README) |
| 13:20 | รวมงานครั้งสุดท้าย · `kiro-log.ps1` · commit kiro-logs/ | รวมงาน · `kiro-log.ps1` · commit kiro-logs/ |
| 13:20–13:50 | กดเตรียมเดโม · อัดวิดีโอสำรองตาม `docs/demo-video.md` (≤ 3 นาที) | ทำสไลด์ ≤ 8 หน้าตาม `docs/pitch.md` |
| 13:50–14:00 | push ครั้งสุดท้าย · ตั้ง repo เป็น Public หรือแชร์สิทธิ์ · ส่ง repo + Kiro log + วิดีโอ + สไลด์ | ตรวจว่าส่งครบ |
| 14:45–18:00 | พิตช์ด้วยเครื่อง A ผ่าน HDMI (hub :8088, Ollama ในเครื่อง) · ปิดคอนเทนเนอร์ของเลนก่อนด้วย `scripts\stop-lanes.ps1` | ถือมือถือเปิดแท็บคนขับ/คู่ค้าช่วยเดโม |

ถ้ารอบไหนเสร็จก่อนเวลา เริ่มรอบถัดไปได้เลย ถ้าเกินเวลา 5 นาที สั่งเลนนั้น "หยุดงานใหม่ commit ส่วนที่รันได้" แล้วรวมเท่าที่มี เวลา 12:50 และ 13:20 เลื่อนไม่ได้

## W0 — คำสั่ง

**เครื่อง A** (หลัง 09:45 เท่านั้น)

```powershell
gh repo create <org>/<repo> --private --clone; cd <repo>
tar -xf <path>\khaya-starter-pack-C-multipane.zip
Remove-Item README-pack.md
mkdir samples; Copy-Item <path>\รูปทดสอบ\* samples\
notepad docs\extra-requirement.md          # จดโจทย์เพิ่มที่ผู้จัดประกาศ (ไม่มีก็เขียน "ไม่มี")
git add -A; git commit -m "เริ่มโปรเจกต์: steering และเอกสาร"; git push -u origin main
powershell -ExecutionPolicy Bypass -File scripts\pane.ps1 -Lane HUB -Wave W0     # Kiro ทำโครงเครื่องมือ ~10 นาที
```

เมื่อ Kiro commit "[HUB] โครงเครื่องมือ" แล้ว ปิดแชตนั้นแล้ว:

```powershell
git push
powershell -ExecutionPolicy Bypass -File scripts\lanes.ps1 -Machine A
powershell -ExecutionPolicy Bypass -File scripts\panes.ps1 -Wave W1
```

**เครื่อง B** (ทันทีที่ A push ครั้งแรก)

```powershell
git clone https://github.com/<org>/<repo>.git; cd <repo>
powershell -ExecutionPolicy Bypass -File scripts\lanes.ps1 -Machine B
powershell -ExecutionPolicy Bypass -File scripts\panes.ps1 -Wave W1
```

`.env` ของ hub: เครื่อง A ใช้ Ollama (เว้น AI_PROVIDER ว่าง) ใส่ `ANTHROPIC_API_KEY` ไว้สำรองได้ · เครื่อง B ใส่ `ANTHROPIC_API_KEY` ใน hub ถ้าจะลอง AI จริงบนเครื่อง B
เลนทุกเลน (ยกเว้น A-ai) เป็น `AI_PROVIDER=mock` สำหรับสคริปต์ทดสอบเท่านั้น **เดโมใช้ hub ของเครื่อง A ที่ใช้ AI จริงเสมอ**

## ระหว่างรอบ / รวมงาน

- ดูทุกเลน: `scripts\status.ps1` · รอทุกช่องพิมพ์ `LANE DONE <เลน> W<n>`
- ท้ายรอบ: `scripts\merge.ps1` (รวม → build → smoke → push, จัดการลำดับ push ของสองเครื่องเอง) → เมื่อทั้งสองเครื่อง push แล้ว `scripts\sync.ps1` → อ่าน hash ให้กัน → ปิดหน้าต่างเก่า → `scripts\panes.ps1 -Wave W<n+1>`
- merge หยุดที่ conflict หรือ build ไม่ผ่าน: พิมพ์ในช่อง HUB

```text
HUB: merge.ps1 หยุดเพราะ <conflict / build ไม่ผ่าน> ดู git status, error ของ build และ docker compose logs app --tail 100
รวมทั้งสองฝั่งโดยยึด contract.md และตารางเจ้าของไฟล์ใน docs/lanes/W<n>/README.md ห้ามลบงานของเลนใด แก้ให้น้อยที่สุดจน build ผ่าน แล้ว git add และ git commit (ห้าม push)
```

  แล้วรัน merge.ps1 ซ้ำ
- เลนเสร็จก่อนและงานรอบถัดไปไม่พึ่งใคร: `merge.ps1 -Lanes <เลน>` → `sync.ps1 -Lanes <เลน>` → ในช่องนั้น `.\scripts\pane.ps1 -Lane <เลน> -Wave W<n+1>`
- แชตของเลนหลงทาง: Ctrl+C แล้ว `.\scripts\pane.ps1 -Lane <เลน> -Wave W<n>` ในช่องเดิม (แชตใหม่ อ่าน git log แล้วทำต่อ)
- เลนแก้ไฟล์ของเลนอื่น: `ไฟล์ <x> เป็นของ <เลน> ในรอบนี้ ย้อนการแก้ด้วยมือ (ห้าม git checkout) แล้วเขียนคำขอใน docs/handoff/<เลนนี้>.md`
- บั๊ก: ส่งในช่องของเลนเจ้าของไฟล์ `แก้บั๊ก: <อาการ> ทำซ้ำโดย <ขั้นตอน> ควรได้ <ผลที่ถูก> แก้ให้น้อยที่สุดในไฟล์ของเลนนี้ แล้ว commit`

## จุดตรวจด้วยตา

| เวลา | ตรวจบน hub | ไม่ผ่านทำอย่างไร |
|---|---|---|
| 10:57 | `/login`, `/member?as=member01`, `/driver?as=driver1`, `/partner?as=partner1`, `/admin?as=admin` เปิดได้ | A-core, A-ui แก้ต่อ 10 นาทีต้น W2 ก่อนงานใหม่ |
| 11:52 | แนบรูปจริงเห็น AI 3 ขั้น + คำแนะนำ → แจ้งรับ → หมุดใหม่บน /admin/dispatch โดยไม่รีเฟรช | W3 เลนเจ้าของจุดที่พังแก้ก่อน งาน W3 ของเลนนั้นลดเหลือข้อที่จำเป็น |
| 12:50 | เดินครบเส้นทาง 4 แท็บ + สั่งงานผู้จัดรถเห็น AI 3 ขั้นแล้วกดยืนยัน | W4 ทุกเลนแก้จุดที่พังก่อนทำเอกสาร |
| 13:20 | `/admin/demo` ✓ ทุกข้อ, `node tests/e2e_demo.mjs` ผ่าน, `/api/ai/status` ไม่ใช่ mock | แก้เฉพาะสิ่งที่ทำให้เดโมพัง |

## ตัดอะไรก่อน (ถ้าเวลาไม่พอ)

| ลำดับ | ตัด | ผล |
|---|---|---|
| 1 | สอน AI ด้วยตัวอย่าง (W3 A-ai ข้อ 1–3, ส่วนตัวอย่างในหน้า AI) | pipeline ยังมี retrieve จาก knowledge + ราคา |
| 2 | หน้า AI ของผู้ดูแล (W3 A-flow ข้อ 2) | AiTrace ยังอยู่ในหน้าสมาชิกและหน้าจัดรถ |
| 3 | ภาพรวมผู้ดูแล (W3 B-dash ข้อ 4 ส่วน Overview) | FinanceCard ยังอยู่ในหน้าจัดรถ |
| 4 | ทางสำรองส่งที่ศูนย์ / คู่ค้ายืนยันยอด | การเงินยังแสดงได้ |
| ห้ามตัด | แจ้งรับด้วยรูป + AI pipeline, จัดเส้นทาง + หมุดสด, คำสั่งผู้จัดรถ AI pipeline, ยืนยัน QR + รับของ, ส่งโรงงาน + ยอดเงิน, ปุ่มเตรียมเดโม | |

## กันตัดสิทธิ์และกันเสียคะแนน

- **ห้าม commit ใด ๆ ใน repo ใหม่ก่อน 09:45** ห้ามสร้าง repo จาก template หรือ fork ที่มีประวัติเก่า ห้ามคัดลอกโฟลเดอร์ `.git` (zip ไม่มีให้แล้ว)
- **ผลลัพธ์ต้องมาจากการคำนวณหรือ AI จริงในวันนั้น** ก่อนส่งค้น repo: ไม่มี ai_json, คำแนะนำ, หรือตัวเลขความแม่นเขียนตายตัว (W4 A-ai ตรวจให้) · เดโมห้ามเปิด AI_PROVIDER=mock
- **ข้อมูลสาธิต** (คำขอตัวอย่าง, สถานะ "ระหว่างวัน", ยอดเงินที่ seed สร้าง) มีป้าย "ข้อมูลสาธิต" และพิตช์ต้องพูดว่าเป็นข้อมูลสาธิต ห้ามพูดว่าเป็นผลจริง
- **Kiro Activity Log**: ห้ามลบ session ของ Kiro ห้ามใช้ Claude Code หรือเขียนฟีเจอร์ด้วยมือ (log ต้องสะท้อนงานจริง) 13:20 รัน `kiro-log.ps1` ทั้งสองเครื่อง และทำตามวิธี export ของผู้จัดถ้ามี
- **10 นาทีไม่ crash**: ก่อนขึ้นเวที `stop-lanes.ps1` → กดเตรียมเดโม → เปิดแท็บไว้ล่วงหน้า 4 แท็บ · เน็ตงานล่ม: แผนที่ใช้อินเทอร์เน็ต ให้มี hotspot มือถือสำรอง (AI ใช้ Ollama ในเครื่องไม่พึ่งเน็ต)
- **วิดีโอสำรอง** อัดไว้เสมอ (ใช้เมื่อเดโมพังเท่านั้น หัก 5 คะแนน)

## เครดิตและสิทธิ์ของ Kiro

- credential เดียว $400 ใช้ร่วม 10 แชต (2 hub + 8 เลน) ตรวจยอด 11:00 และ 12:30 ถ้าใช้ไปเกิน 60% ตอน 11:00 ลดเลนตามตาราง:

| ปิดเลน | งานย้ายไป |
|---|---|
| A-flow | A-ui |
| B-admin | B-drop (โจทย์เพิ่มย้ายไปเลนที่ว่างก่อน) |
| A-ai | A-core (อย่าปิดถ้าเลี่ยงได้ — เป็นคะแนน AI) |
| B-dash | B-route |

  สั่งเลนที่รับงาน: `Lane A-ui, wave W2: also do every item in docs/lanes/W2/A-flow.md (you own A-flow's files too)`
- ถ้าผู้จัดไม่ให้ใช้ credential เดียวสองเครื่องพร้อมกัน: ใช้ชุด 4 บนเครื่อง A แทน (zip เดียวกัน เปลี่ยนแค่คำสั่ง)
- สคริปต์เปิด Kiro ด้วย `--trust-all-tools` (คนกดอนุมัติ 4 ช่องไม่ทัน) steering ห้ามคำสั่ง git ที่เขียนประวัติและห้ามแตะไฟล์นอกโฟลเดอร์ ใช้ `-Ask` ถ้าอยากให้ถามก่อน
- ถ้า agent `khaya` โหลดไม่ได้: `panes.ps1 -Wave W<n> -NoAgent` · ถ้า `wt` ใช้ไม่ได้: `-Windows` หรือ `-Ide`
- git ขึ้น "dubious ownership": `git config --global --add safe.directory <path>` (เกิดเมื่อโฟลเดอร์ถูกสร้างจาก PowerShell แบบ admin)

## สิ่งที่ทดสอบแล้วและยังไม่ได้ทดสอบ

ทดสอบแล้วใน repo ทดลอง (Windows 11, kiro-cli 3.6.0): agent `khaya` ผ่าน validate, lanes / merge (ชนกัน, อีกเครื่อง push ก่อน) / sync / status / kiro-log / stop-lanes, ส่งพารามิเตอร์ให้ kiro-cli, คำสั่ง wt ของตาราง
ยังไม่ได้ทดสอบ: หน้าต่าง wt จริง, Kiro รับ prompt แรกทาง command line, 10 แชตบน credential เดียว, เวลาจริงของแต่ละรอบบน Kiro (รอบสั้นกว่าที่ซ้อม ใช้ "ตัดอะไรก่อน" เมื่อเกินเวลา)

## ไฟล์

| | |
|---|---|
| steering | `.kiro/steering/product.md` (กติกาการแข่ง + AI pipeline + ห้ามผลปลอม + เกณฑ์ตัดสิน), `tech.md`, `structure.md`, `contract.md` (สัญญา + Core API + pipeline + knowledge), `team.md` (กติกาเลน), `check.md` |
| งาน | `docs/lanes/W0/HUB.md`, `docs/lanes/W1..W4/README.md` (ตารางเจ้าของไฟล์) + `<เลน>.md` 8 ไฟล์ต่อรอบ |
| อื่น ๆ | `docs/extra-requirement.md` (โจทย์เพิ่ม), `docs/reference/yaek-took-pilot-districts.html` (ข้อมูลเขตทดลอง), `docs/starter-prompt.md` (สเปกเต็ม), `docs/handoff/<เลน>.md` |
| สคริปต์ | `lanes.ps1` (`-Machine A\|B\|All`), `pane.ps1`, `panes.ps1` (`-NoHub`), `merge.ps1`, `sync.ps1`, `status.ps1`, `stop-lanes.ps1`, `kiro-log.ps1`, `common.ps1` |
