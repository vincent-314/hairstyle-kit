"""Battle-tested identity-locked hairstyle transfer & facial diagnosis prompts."""

from __future__ import annotations


def build_tryon_prompt(
    title: str,
    description: str = "",
    gender: str = "female",
    lang: str = "zh",
) -> str:
    """Build a strict identity-preserving hairstyle transfer prompt.

    Designed specifically to handle both single-view and multi-view (2x2 / 3-view)
    white-mannequin hairstyle reference sheets without leaking mannequin texture,
    sunglasses, necklaces, beards, grid dividers, or embedded title text.
    """
    style_spec = f"{title}（{description}）" if description else title
    is_male = gender.lower() in ("male", "m", "man", "men")

    if lang.lower().startswith("en"):
        extra_ban = (
            "sunglasses, facial hair/beards, text overlays, or multi-panel grids"
            if is_male
            else "pearl necklaces, earrings from the reference, text watermarks, or multi-panel grids"
        )
        return (
            f"Replace ONLY the hairstyle of the real person in Image 1 with the hairstyle "
            f"shown on the reference mannequin in Image 2: [{style_spec}]. "
            f"Strictly preserve the exact face identity, facial features, bone structure, "
            f"skin tone, expression, pose, clothing, lighting, and background of Image 1 unchanged. "
            f"Transfer only the cut silhouette, bangs, layering, curl pattern, volume, and hair color "
            f"from Image 2 so it blends naturally with the real hairline and studio lighting. "
            f"Output ONE single photorealistic portrait photograph. Do NOT output a collage or grid, "
            f"and do NOT carry over mannequin plastic material, {extra_ban}."
        )

    if is_male:
        return (
            f"将图1中人物的发型精准替换为图2参考假人头展示的【{style_spec}】发型。"
            "严格保持图1人物的真实面部五官、脸型、肤色、表情、眼镜、姿态、服装、光影与背景环境完全不变；"
            "仅提取图2中发型的剪裁轮廓、刘海形态、层次纹理、卷度与发色，并自然贴合到真人头型与发际线上。"
            "输出单张高清写实人像照片，严禁拼图或多视角网格，严禁保留假人头材质、参考图中的墨镜、胡须或任何文字标签。"
        )

    return (
        f"将图1中人物的发型精准替换为图2参考假人头展示的【{style_spec}】发型。"
        "严格保持图1人物的真实面部五官、脸型、肤色、妆容、表情、姿态、服装、光影与背景环境完全不变；"
        "仅提取图2中发型的长度、刘海形态、层次弧度、卷度、扎发结构与发色，并自然融合到真人发际线与肩颈处。"
        "输出单张高清写实人像照片，严禁拼图或多视角网格，严禁保留假人头材质、参考图中的珍珠项链或任何水印文字。"
    )


DIAGNOSIS_SYSTEM_PROMPT = """你是一位资深的亚洲面部美学与发型架构顾问。
请根据用户上传的正面人像照片与候选发型列表，输出严格合法的 JSON（不要输出任何 Markdown 代码块以外的解释文字），字段结构如下：
{
  "client_label": "客户档案编号或昵称",
  "face_shape": "脸型定性（如：柔润鹅蛋微圆 / 温和方圆脸 / 轻菱形脸）",
  "facial_thirds": "三庭估算比例（如：1 : 1.04 : 0.96）",
  "crown_advice": "颅顶高度建议（如：建议垫高 1.5cm）",
  "golden_zone": "黄金长度适配区（如：下颌至锁骨下 3cm）",
  "cheekbone_note": "颧骨与太阳穴修饰要点（14字以内）",
  "jawline_note": "下颌与脸周修饰要点（14字以内）",
  "top_recommendations": [
    {
      "code": "候选发型编号",
      "name": "发型名称",
      "reason": "12字以内核心显瘦/适配理由"
    }
  ],
  "avoid_styles": [
    {
      "code": "候选发型编号",
      "name": "发型名称",
      "tag": "慎选标签（如：慎选 · 易显脸宽）",
      "reason": "24字以内具体不适配原因"
    }
  ],
  "tony_spec": {
    "length": "给理发师的精准长度描述",
    "bangs": "刘海结构与转折点描述",
    "layers": "层次起点与收尾方式",
    "perm": "烫卷杠号或垫顶建议"
  },
  "color_swatches": [
    {"name": "冷黑茶", "hex": "#2A221E"},
    {"name": "摩卡棕", "hex": "#593C2C"},
    {"name": "蜂蜜栗", "hex": "#7A5438"}
  ]
}
要求：
1. top_recommendations 必须精确返回 3 项，avoid_styles 必须精确返回 2 项，color_swatches 返回 3 项。
2. 所有描述简洁、客观、专业、不吹嘘、不使用“100%”“绝对”“最”等极限广告词。
3. 严禁虚构不存在于候选列表中的发型编号。
"""
