---
inclusion: manual
---
# ตรวจท้ายรอบ (ของเลน)
1. `docker compose up -d --build` ในโฟลเดอร์นี้สำเร็จ และ `docker compose logs app --tail 50` ไม่มี Traceback
   (W1 ของเลนที่ยังไม่มีโครงระบบ ข้ามข้อ 1–2 แล้วรันสคริปต์ *_check.py ในคอนเทนเนอร์ชั่วคราวแทน)
2. `node tests/smoke_pages.mjs` เปิดทุกหน้าได้โดยไม่มี JS error (tests/lib.mjs ใช้พอร์ตของ worktree นี้เอง)
3. รันสคริปต์ทดสอบที่ไฟล์รอบของเลนนี้ระบุ
4. ไฟล์ที่เปลี่ยนต้องเป็นของเลนนี้ทั้งหมด:
   `git diff --name-only $(git merge-base HEAD main) HEAD` และ `git status --porcelain`
   เทียบกับตารางใน docs/lanes/W<n>/README.md ถ้ามีไฟล์ของเลนอื่น ให้ย้อนการแก้ไฟล์นั้น (แก้กลับด้วยมือ ห้าม git checkout) แล้วเขียนคำขอใน handoff แทน
5. ไม่มี .env, data/ หรือ LANE.md ค้างจะ commit แล้ว commit งานทั้งหมด (`git status` ต้องว่าง)
6. รายงานเป็นตาราง: สิ่งที่ทำเสร็จ, ผลทดสอบตามจริง (ผ่าน / ไม่ผ่าน / รอรวมงาน / ยังไม่ได้ทดสอบ), สิ่งที่ยังไม่เสร็จ, คำขอที่เขียนใน docs/handoff/
7. บรรทัดสุดท้าย `LANE DONE <เลน> W<n>` หรือ `LANE BLOCKED <เลน> W<n>: <เหตุผล>`
ห้ามบอกว่าผ่านถ้ายังไม่ได้รันจริง
