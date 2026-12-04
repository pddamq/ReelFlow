"""AI Viral Deconstruction & Multi-Style Script Rewriting Engine.

Works with any OpenAI-compatible Chat Completions endpoint
(DeepSeek, Qwen/DashScope, OpenAI, Moonshot, SiliconFlow, local Ollama).
Provides deterministic heuristic analysis when no API key is set yet so users
can immediately experience the complete AI Workbench UI.
"""

from __future__ import annotations

import json
import re
from typing import Any

import httpx
from sqlalchemy import desc, select

from app.config import get_effective_setting
from app.core.task_runner import JobContext
from app.database import session_scope
from app.models import AIAnalysis, MediaAsset, Transcript


SYSTEM_PROMPT = """You are an elite Douyin / TikTok short-video growth strategist and viral script director.
Analyze the provided video metadata and transcript, then respond ONLY with a valid JSON object matching this exact schema:
{
  "viral_score": 88,
  "scores": {"hook": 90, "pacing": 85, "emotion": 82, "value": 91, "cta": 84},
  "summary": "Concise 2-sentence diagnosis of why this video retains viewers.",
  "golden_3s": {
    "hook_type": "悬念反常识 / 痛点直击 / 结果前置",
    "original_opening": "exact opening line",
    "why_it_works": "psychological mechanism",
    "improvement_tip": "how to make the first 3 seconds even stronger"
  },
  "storyboard": [
    {"stage": "0-3s 黄金钩子", "visual": "特写+大字标题", "purpose": "阻断划走", "tip": "语速加快20%"}
  ],
  "rewrites": [
    {
      "style": "干货犀利版",
      "hook": "开场第一句",
      "script": "完整口播二创脚本",
      "estimated_seconds": 35
    },
    {
      "style": "故事共鸣版",
      "hook": "开场第一句",
      "script": "完整口播二创脚本",
      "estimated_seconds": 45
    },
    {
      "style": "强互动引流版",
      "hook": "开场第一句",
      "script": "完整口播二创脚本",
      "estimated_seconds": 30
    }
  ],
  "titles": ["标题1", "标题2", "标题3", "标题4", "标题5"],
  "hashtags": ["#标签1", "#标签2", "#标签3", "#标签4", "#标签5"]
}
Do not wrap the JSON in markdown fences or add prose outside the JSON object."""


def _extract_json_block(raw: str) -> dict[str, Any]:
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```[a-zA-Z]*\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end != -1 and end > start:
        cleaned = cleaned[start : end + 1]
    return json.loads(cleaned)


async def _call_openai_compatible_llm(
    *,
    title: str,
    platform: str,
    transcript_text: str,
    target_niche: str,
    tone: str,
) -> tuple[dict[str, Any], str, str]:
    api_key = str(get_effective_setting("llm_api_key") or "").strip()
    base_url = str(get_effective_setting("llm_base_url") or "https://api.deepseek.com/v1").rstrip("/")
    model = str(get_effective_setting("llm_model") or "deepseek-chat")
    provider = str(get_effective_setting("llm_provider") or "openai-compatible")

    user_prompt = (
        f"平台: {platform}\n"
        f"视频标题: {title}\n"
        f"目标二创赛道: {target_niche}\n"
        f"期望口播风格: {tone}\n"
        f"原视频字幕/口播文案:\n{transcript_text[:6000]}\n\n"
        "请基于以上内容输出完整的 JSON 拆解报告和 3 套可直接开拍的同款二创脚本。"
    )

    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    payload = {
        "model": model,
        "temperature": 0.7,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
    }

    async with httpx.AsyncClient(timeout=90) as client:
        resp = await client.post(f"{base_url}/chat/completions", headers=headers, json=payload)
        resp.raise_for_status()
        data = resp.json()
        content = data["choices"][0]["message"]["content"]
        parsed = _extract_json_block(content)
        return parsed, provider, model


def _build_local_heuristic_analysis(
    *,
    title: str,
    transcript_text: str,
    target_niche: str,
    tone: str,
) -> dict[str, Any]:
    lines = [ln.strip() for ln in transcript_text.splitlines() if ln.strip()]
    opening = lines[0] if lines else f"先别划走，今天拆解《{title}》的核心方法！"
    body = " ".join(lines[1:-1]) if len(lines) > 2 else "通过标准化工作流把繁琐重复步骤压缩到 3 分钟完成。"
    ending = lines[-1] if len(lines) > 1 else "评论区回复关键词领取完整资料清单！"

    has_question = ("?" in opening) or ("？" in opening) or ("为什么" in opening)
    has_cta = any(k in ending for k in ("评论", "关注", "点赞", "收藏", "领取", "Follow", "comment"))

    hook_score = 91 if has_question else 82
    cta_score = 89 if has_cta else 76
    pacing_score = 86 if 3 <= len(lines) <= 12 else 80
    value_score = 88
    emotion_score = 84
    overall = round((hook_score + cta_score + pacing_score + value_score + emotion_score) / 5)

    return {
        "viral_score": overall,
        "scores": {
            "hook": hook_score,
            "pacing": pacing_score,
            "emotion": emotion_score,
            "value": value_score,
            "cta": cta_score,
        },
        "summary": (
            f"该内容采用「强停顿开场 + 痛点反差 + 效率方案 + 行动召唤」的四段式爆款结构，前3秒信息密度高。"
            f"（当前为本地启发式分析，在「系统设置」填入 DeepSeek / 通义千问 / OpenAI / Ollama Key 即可启用大模型深度拆解）"
        ),
        "golden_3s": {
            "hook_type": "疑问反差 + 利益前置" if has_question else "痛点直击型开场",
            "original_opening": opening,
            "why_it_works": "利用“高投入低产出”的常见痛点制造认知冲突，同时承诺给出即刻可用的解决方案，有效压低3秒跳出率。",
            "improvement_tip": "建议第1秒画面直接展示最终成品对比图或核心数据大字，口播前4个字重读并配清脆提示音。",
        },
        "storyboard": [
            {
                "stage": "0-3s 黄金钩子",
                "visual": "人物近景 + 顶部高对比黄字标题",
                "purpose": "打断信息流惯性划走",
                "tip": "删除所有客套开场白，第一帧直接抛反常识结论",
            },
            {
                "stage": "3-12s 痛点放大",
                "visual": "快节奏 B-roll 切镜展示传统低效流程",
                "purpose": "引发目标受众强烈代入感",
                "tip": "每 2.5 秒切换一次景别或贴纸关键词，保持视觉新鲜度",
            },
            {
                "stage": "12-28s 解决方案演示",
                "visual": "录屏操作演示 + 局部放大动效",
                "purpose": "提供可复制的干货获得感，拉高完播与收藏",
                "tip": "把复杂步骤压缩成“1-2-3步”，降低观众理解门槛",
            },
            {
                "stage": "28-35s 评论区转化",
                "visual": "口播引导 + 底部弹出关键词提示条",
                "purpose": "触发评论互动推流与粉丝沉淀",
                "tip": "给出具体可执行的互动指令（如扣关键词/晒场景）",
            },
        ],
        "rewrites": [
            {
                "style": f"{tone}版（{target_niche}）",
                "hook": f"做{target_niche}别再傻傻手动折腾了！这1套本地工作流直接省下80%时间。",
                "script": (
                    f"【0-3s】做{target_niche}别再傻傻手动折腾了！\n"
                    f"【3-10s】很多人每天花三小时重复做同样的低效动作：{body[:60]}……结果产出还跑不赢同行。\n"
                    f"【10-25s】其实只要把流程拆成三步：第一步自动采集对标素材，第二步AI拆解结构改写脚本，第三步批量定时分发，一个人也能跑出小团队的产能。\n"
                    f"【25-32s】想要这套{target_niche}全链路清单的朋友，点赞收藏，评论区扣“666”直接分享给你！"
                ),
                "estimated_seconds": 32,
            },
            {
                "style": f"故事共鸣版（{target_niche}）",
                "hook": f"上个月我差点放弃做{target_niche}，直到我把这套自动化流程跑通……",
                "script": (
                    f"【0-3s】上个月我差点放弃做{target_niche}，因为实在太耗精力了。\n"
                    f"【3-14s】每天熬夜找选题、扒文案、剪视频，流量还一直卡在500播放。后来我复盘了50条爆款发现，真正拉开差距的不是熬夜，而是复用爆款结构。\n"
                    f"【14-32s】我把拆解、切片和定时发布全部搬到了本地工作台，现在每天只花20分钟审核微调，内容稳定日更，数据直接翻了三倍。\n"
                    f"【32-40s】如果你也在做{target_niche}卡瓶颈，关注我，下期手把手演示怎么0成本搭起来！"
                ),
                "estimated_seconds": 40,
            },
            {
                "style": f"强互动引流版（{target_niche}）",
                "hook": f"敢不敢测一下？30秒看懂你为什么在{target_niche}总是做不出爆款！",
                "script": (
                    f"【0-3s】30秒测一下，你为什么在{target_niche}总做不出爆款？\n"
                    f"【3-12s】第一，前3秒还在做自我介绍；第二，内容没有给观众立刻收藏的理由；第三，发布全靠心情没有固定节奏。\n"
                    f"【12-24s】把今天这条视频里的四段式模板套进去，今晚发下一条就能看到完播率变化！\n"
                    f"【24-30s】你目前卡在哪一步？在评论区打 1、2 或 3，我逐条帮你诊断！"
                ),
                "estimated_seconds": 30,
            },
        ],
        "titles": [
            f"做{target_niche}别再纯手搓了！这套本地AI工作流效率直接翻5倍",
            f"为什么别人一条就爆？拆解《{title[:18]}》背后的黄金3秒公式",
            f"1个人顶1个团队！{target_niche}从采集到自动发布全链路实操",
            f"别再熬夜剪辑了：开源免费的本地短视频AI工厂太香了",
            f"完播率飙升秘密：{target_niche}爆款脚本的4步万能模板",
        ],
        "hashtags": [
            f"#{target_niche}",
            "#AI效率工具",
            "#短视频运营",
            "#爆款拆解",
            "#开源神器",
            "#自媒体干货",
        ],
    }


def _safe_score(val: Any, default: int = 82) -> int:
    try:
        if isinstance(val, str):
            m = re.search(r"\d+(?:\.\d+)?", val)
            if not m:
                return default
            num = float(m.group(0))
        else:
            num = float(val)
        return max(0, min(100, int(round(num))))
    except Exception:
        return default


def _normalize_scores(raw: Any) -> dict[str, int]:
    if not isinstance(raw, dict):
        return {"hook": 82, "pacing": 80, "emotion": 80, "value": 82, "cta": 78}
    return {str(k): _safe_score(v, 80) for k, v in raw.items()}


async def analyze_viral_media(
    media_id: str,
    *,
    target_niche: str = "科技与AI工具",
    tone: str = "干货犀利",
    custom_transcript: str | None = None,
    ctx: JobContext | None = None,
) -> AIAnalysis:
    """Run viral breakdown & script rewriting and persist AIAnalysis."""
    async with session_scope() as session:
        asset = await session.get(MediaAsset, media_id)
        if not asset:
            raise ValueError(f"MediaAsset not found: {media_id}")

        stmt = (
            select(Transcript)
            .where(Transcript.media_id == media_id)
            .order_by(desc(Transcript.created_at))
            .limit(1)
        )
        latest_tr = (await session.execute(stmt)).scalar_one_or_none()

    transcript_text = (custom_transcript or "").strip() or (latest_tr.full_text if latest_tr else "")
    transcript_id = latest_tr.id if latest_tr else ""
    if not transcript_text:
        transcript_text = f"{asset.title}\n{asset.description or '待补充语音字幕内容'}"

    api_key = str(get_effective_setting("llm_api_key") or "").strip()
    provider_setting = str(get_effective_setting("llm_provider") or "").lower()
    use_real_llm = bool(api_key) or provider_setting == "ollama"

    result: dict[str, Any] | None = None
    provider_used = "local-heuristic"
    model_used = "reelflow-ViralAnalyzer-v1"

    if use_real_llm:
        try:
            if ctx:
                await ctx.update(
                    progress=45,
                    message=f"Calling LLM ({get_effective_setting('llm_model')}) for viral deconstruction...",
                )
            result, provider_used, model_used = await _call_openai_compatible_llm(
                title=asset.title,
                platform=asset.platform,
                transcript_text=transcript_text,
                target_niche=target_niche,
                tone=tone,
            )
        except Exception as exc:
            if ctx:
                await ctx.update(log=f"LLM call failed, falling back to local analyzer: {exc}")

    if result is None:
        if ctx:
            await ctx.update(progress=60, message="Running local structured viral analysis...")
        result = _build_local_heuristic_analysis(
            title=asset.title,
            transcript_text=transcript_text,
            target_niche=target_niche,
            tone=tone,
        )

    async with session_scope() as session:
        analysis = AIAnalysis(
            media_id=media_id,
            transcript_id=transcript_id,
            provider=provider_used,
            model_name=model_used,
            target_niche=target_niche,
            tone=tone,
            viral_score=_safe_score(result.get("viral_score"), 82),
            scores_json=json.dumps(_normalize_scores(result.get("scores")), ensure_ascii=False),
            summary=str(result.get("summary", "")),
            golden_3s_json=json.dumps(result.get("golden_3s") if isinstance(result.get("golden_3s"), dict) else {}, ensure_ascii=False),
            storyboard_json=json.dumps(result.get("storyboard") if isinstance(result.get("storyboard"), list) else [], ensure_ascii=False),
            rewrites_json=json.dumps(result.get("rewrites") if isinstance(result.get("rewrites"), list) else [], ensure_ascii=False),
            titles_json=json.dumps(result.get("titles") if isinstance(result.get("titles"), list) else [], ensure_ascii=False),
            hashtags_json=json.dumps(result.get("hashtags") if isinstance(result.get("hashtags"), list) else [], ensure_ascii=False),
        )
        session.add(analysis)
        await session.flush()
        return analysis
