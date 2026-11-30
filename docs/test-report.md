# รายงานผลทดสอบ W4 (เลน B-drop)

รันบน main a3987cf (รวม W3+W4 ของเครื่อง A) ในเครื่อง B พอร์ต 8093 · `.env` AI_PROVIDER=mock (ไม่มี Ollama บนเครื่อง B)

| สคริปต์ | ผล | หมายเหตุ | เจ้าของ |
|---|---|---|---|
| tests/a_ai_check.py | ผ่าน | | A-ai |
| tests/a_request_check.py | ผ่าน | | A-flow |
| tests/b_dash_check.py | ผ่าน | | B-dash |
| tests/b_loads_check.py | ผ่าน | | B-drop |
| tests/b_planner_check.py | ผ่าน | | B-route |
| app.services.dispatch_selftest | ผ่าน | | B-route |
| app.services.dropoff_selftest | ผ่าน | | B-drop |
| knowledge.selftest | ผ่าน | เฉลี่ย 0.02 ms ต่อครั้ง | B-admin |
| tests/a_foundation.mjs | ผ่าน | | A-core |
| tests/a_driver.mjs | ผ่าน | | A-core / A-ui |
| tests/b_demo.mjs | ผ่าน | | B-route |
| tests/b_dispatch.mjs | ผ่าน | | B-dash |
| tests/b_dropoff.mjs | ผ่าน | | B-drop |
| tests/b_extra.mjs | ผ่าน | | B-admin |
| tests/e2e_demo.mjs | ผ่าน | | A-core |
| tests/smoke_pages.mjs | ผ่าน | ต้อง `npm install` ใน tests/ และตั้ง CHROME_PATH (รันแรกขาด puppeteer-core ในเครื่องนี้ ไม่ใช่บั๊กโค้ด) รันครั้งเดียว ผ่านทุกหน้า รวมเดินเองฝั่งคนขับ | A-ui |
| tests/a_member.mjs | ต้องรันบนเครื่อง A | ไม่ผ่าน 1 จาก 11: "โหมดเป็น manual ไม่ใช่ mock" (ไม่มี AI จริงบนเครื่อง B) รันซ้ำ 1 ครั้ง ผลเดิม | A-flow |
| tests/a_ai.mjs | ต้องรันบนเครื่อง A | ไม่ผ่าน 3 จาก 22: "ไม่ใช่ mock", "ปิด AI แล้วได้ manual", "generate ใช้ข้อความแม่แบบ (rules) ไม่ใช่ mock" รันซ้ำ ผลเดิม | A-ai |
| tests/a_training.mjs | ต้องรันบนเครื่อง A | ไม่ผ่าน 1 จาก 18: "ไม่ตกไปใช้ mock เอง" รันซ้ำ ผลเดิม | A-ai |

ข้อที่ไม่ผ่านทั้ง 3 สคริปต์เป็นข้อที่ขึ้นกับตัวเลือก AI (Ollama อยู่เครื่อง A) ไม่ได้ใช้ mock แทน และไม่พบบั๊กของเลนอื่นที่ต้องแจ้ง
ไม่มี flaky: ไม่มีสคริปต์ที่ล้มครั้งแรกแล้วผ่านตอนรันซ้ำ
