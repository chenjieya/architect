from fastapi import APIRouter, BackgroundTasks, Request
from fastapi.responses import JSONResponse
from ai_eval.config.langfuse_settings import langfuse_settings
from ai_eval.benchmarks.experiment import run_experiment
from ai_eval.utils.verify_signature import verify_signature

router = APIRouter()

@router.post("/api/webhooks/langfuse/experiments")
async def start_experiment(request: Request, background_tasks: BackgroundTasks):
    # 1. 验证签名
    print("jie.chen")
    isvalid = await verify_signature(
        request, langfuse_settings.experiment_webhook_secret
    )
    if not isvalid:
        return JSONResponse({"error": "Invalid Webhook Signature"}, status_code=401)
    # 2. 启动实验
    body = await request.json()
    dataset_name = body["datasetName"]
    name = body.get("name") or f"实验-{dataset_name}"
    description = body.get("description")
    background_tasks.add_task(
        run_experiment, name=name, dataset_name=dataset_name, description=description
    )
    print(f"[jie.chen:fastapi] 测试")
    return JSONResponse({"ok": True}, status_code=202)
