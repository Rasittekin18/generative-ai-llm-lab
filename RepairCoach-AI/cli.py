"""Headless terminal CLI for RepairCoachAI."""

import argparse
from pathlib import Path
import sys

from repair_coach.engine import RepairCoachEngine
from repair_coach.llm import MissingAPIKeyError


def main() -> int:
    parser = argparse.ArgumentParser(
        description="RepairCoachAI - Adım Adım Diferansiyel Tamir Koçu (CLI)"
    )
    parser.add_argument("problem", help="Cihazdaki arıza veya hata kodu açıklaması")
    parser.add_argument("--image", type=Path, default=None, help="Opsiyonel cihaz fotoğrafı yolu")
    args = parser.parse_args()

    try:
        engine = RepairCoachEngine()
    except MissingAPIKeyError as exc:
        print(f"[HATA] {exc}", file=sys.stderr)
        return 1

    img_bytes = args.image.read_bytes() if args.image and args.image.exists() else None
    result = engine.start_diagnosis(user_problem=args.problem, image_bytes=img_bytes)

    while result.is_interrupted and result.interrupt_payload:
        payload = result.interrupt_payload
        print(f"\n--- Adım {payload.get('turn')} ---")
        print(f"Soru: {payload.get('question')}")
        if payload.get("why_this_test"):
            print(f"Neden: {payload.get('why_this_test')}")
        if payload.get("safety_reminder"):
            print(f"Güvenlik: {payload.get('safety_reminder')}")
        if payload.get("suggested_answers"):
            print("Öneriler:", " | ".join(payload["suggested_answers"]))
        user_reply = input("Gözleminiz > ").strip() or "Emin değilim"
        result = engine.submit_observation(result.thread_id, user_reply)

    plan = result.state.get("repair_plan", {})
    print("\n=== NİHAİ TEŞHİS & ÇÖZÜM PLANI ===")
    print(f"Kök Neden: {plan.get('root_cause')}")
    print(f"Güven: %{round(float(plan.get('confidence', 0)) * 100)}")
    print(f"DIY Uygun mu?: {plan.get('diy_feasible')} ({plan.get('difficulty')})")
    print(f"Parça Referansı: {plan.get('part_name_or_code')}")
    print("\nAdımlar:")
    for i, step in enumerate(plan.get("step_by_step_steps", []), start=1):
        print(f"  {i}. {step}")
    print(f"\nServis Özeti: {plan.get('technician_handoff_summary')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
