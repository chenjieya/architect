import asyncio
from langfuse import get_client

# 获取langfuse配置的系统提示词
async def get_prompt(agent_name):
    langfuse = get_client()
    prompt = await asyncio.to_thread(langfuse.get_prompt, agent_name)

    return prompt
    
