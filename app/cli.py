"""CLI 入口"""
import sys

def main():
    if len(sys.argv) < 2:
        print("用法: python -m app.cli {cron|init|api|otc-batch|inst-batch}")
        return

    cmd = sys.argv[1]

    if cmd == "cron":
        from .cron import dispatch_daily
        dispatch_daily()

    elif cmd == "init":
        from .database import init_db
        init_db()
        print("✅ 資料庫表格已建立")

    elif cmd == "api":
        import uvicorn
        uvicorn.run("app.api:app", host="0.0.0.0", port=8080, reload=True)

    elif cmd == "otc-batch":
        from .tasks.batch import finmind_otc_history
        task = finmind_otc_history.delay()
        print(f"OTC batch: task_id={task.id}")

    elif cmd == "inst-batch":
        from .tasks.batch import finmind_institutional_all
        task = finmind_institutional_all.delay()
        print(f"Institutional batch: task_id={task.id}")

    else:
        print(f"未知指令: {cmd}")


if __name__ == "__main__":
    main()
