# ✂️ hairstyle-kit (`hkit`) — 开源 AI 真脸试发与骨相选型报告流水线

[English](./README.md) | **简体中文**

> **剪错一次丑半年？先用自己的真实五官，把常见发型批量试一遍再进理发店。**  
> 一套采用 **Open-Core** 架构的轻量级 CLI 流水线：只需 **1 张正面高清自拍**，即可批量输出 **2K 零五官漂移真脸试发图（档位 A 体验避坑包）**，以及含三庭比例分析、TOP 3 必剪推荐、避雷提醒与托尼沟通参数单的 **超清骨相选型报告（档位 B 深度决策版）**。

<p align="center">
  <img src="./assets/demo_9grid.jpg" width="47%" alt="同脸 9 款日常实剪发型对比九宫格" />
  &nbsp;&nbsp;
  <img src="./assets/demo_report_sample.png" width="47%" alt="hkit report 实机渲染的超清选型报告" />
</p>

*（左图：100% 原创无肖像版权风险的同脸 9 款亚洲日常发型对比；右图：由本仓库 `hkit report` 命令直接渲染输出的 `2484 × 3312` 2x 视网膜级选型报告。）*

---

## 为什么做 `hairstyle-kit`？

市面上绝大多数免费“AI 换发型”App 有三个通病：**把原生脸 P 成千篇一律的网红模板**、**发际线像生硬贴假发**、**只给图却不告诉你为什么显瘦以及怎么跟理发师沟通**。

本项目用**「大模型生图 + 视觉骨相结构化诊断 + 确定性代码排版」**混合范式一次解决：

1. **素材库智能去重（`hkit dedup`）**：结合 `SHA-256` 精确哈希 + `dHash` + 归一化灰度余弦相似度（含水平镜像检测），自动剔除空白图、低清图与同款重复图，输出目检拼图与标准 `manifest.json`。
2. **原生五官锁定换发（`hkit tryon`）**：原生适配 **火山方舟 Seedream（5.5 / 5.0）** 与 **OpenAI 兼容多图生图接口**；内置经过 68 款男/女多视角假人头实测的防串扰提示词，只提取发型轮廓、刘海与层次，严禁带入假人头材质、网格分割线、墨镜、胡须、珍珠项链或文字水印。
3. **三庭五眼骨相诊断（`hkit diagnose`）**：调用任意 OpenAI 兼容视觉大模型（GPT-4o / Doubao Vision / Qwen-VL / Gemini 等），输出严格 JSON 格式的脸型分析、TOP 3 推荐、避雷款式、显白发色色卡与托尼参数单。
4. **零乱码超清报告渲染（`hkit report`）**：绝不让扩散模型画中文字！直接把结构化 JSON + 真脸试发图注入杂志风 HTML/CSS/SVG 模板，自动调用本机 Chrome/Edge 无头渲染输出 **2484 × 3312** 清晰报告（无需下载 Playwright 驱动）。

```mermaid
flowchart LR
  A["本地原始发型参考文件夹"] -->|"hkit dedup"| B["去重 manifest.json + 目检拼图"]
  C["用户正面清晰自拍 (1-3张)"] --> D["hkit tryon\n(火山方舟 Seedream / OpenAI 兼容)"]
  B --> D
  D --> E["档位 A：2K 真脸试发图\n+ 带标签九宫格对比图 (hkit grid)"]
  C --> F["hkit diagnose\n(视觉大模型骨相诊断 JSON)"]
  B --> F
  E --> G["hkit report\n(HTML/CSS/SVG -> Chrome 2x 渲染)"]
  F --> G
  G --> H["档位 B：高定选型决策报告 PNG"]
```

---

## 60 秒免 API Key 干跑演练（Dry-Run 链路验证）

> **说明**：`--provider dry-run` **不会**在本地免费跑 AI 生图，而是使用仓库内置的 9 张原创示例图跳过外部 API 请求，帮你 5 秒验证本机 Python、Pillow 拼图与 Chrome 2× 报告渲染链路是否正常。要给**自己的真人自拍**真实换发与骨相诊断，请在下方配置火山方舟 Seedream 或 OpenAI 兼容 API Key 并切换 `--provider ark` / `--provider openai`。

### 1. 环境准备
- **Python 3.10+**
- 唯一运行时依赖：**Pillow**（极简轻量化，无繁重依赖）
- 本机安装 **Chrome 或 Edge** 浏览器（用于 `hkit report` 高清渲染，自动探测路径）

### 2. 安装与自检

```bash
git clone https://github.com/vincent-314/hairstyle-kit.git
cd hairstyle-kit
pip install -e .
hkit doctor
```

### 3. 一键跑通 `--provider dry-run` 链路演练（5 秒出图）

```bash
hkit pipeline \
  --portrait assets/demo_styles/sample_portrait.jpg \
  --styles assets/demo_styles/manifest.example.json \
  --out ./output/demo_run \
  --provider dry-run
```

运行完成后，会在 `./output/demo_run/` 立即得到：
- `tier_a_comparison_grid.jpg`（带标签 3×3 九宫格对比大图）
- `diagnosis.json`（结构化脸型与托尼参数 JSON）
- `tier_b_consultation_report.png`（`2484 × 3312` 高定选型报告成图）

---

## 接入真实大模型跑生产（照片放哪？Key 怎么配？）

### 1. 配置 API Key（支持项目 `.env` 或系统环境变量）

`hkit` 读取规则：**优先读取项目根目录 `.env` 中的非空配置，未配置时自动兜底读取系统全局环境变量**（`.env` 已在 `.gitignore` 中屏蔽，绝不会误传 GitHub）：

```bash
cp .env.example .env   # Windows PowerShell 用 copy .env.example .env
```

```env
# 火山方舟（一个 ARK_API_KEY 同时驱动 Seedream 5.5 换发 + 豆包视觉骨相诊断）
ARK_API_KEY=你的火山方舟API_Key
ARK_BASE_URL=https://ark.cn-beijing.volces.com/api/v3
ARK_IMAGE_MODEL=doubao-seedream-5-5-261028
ARK_VISION_MODEL=doubao-seed-2-1-pro-260915

# 可选：OpenAI 兼容视觉/生图大模型接口
OPENAI_API_KEY=你的视觉模型API_Key
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_VISION_MODEL=gpt-4o-mini
```

执行 `hkit doctor`（或 `uv run hkit doctor`），看到 `ark_seedream.configured: true` 即表示就绪。

### 2. 一键初始化本地工作区并放入照片

运行 `hkit init` 自动创建本地工作目录（`work/` 整个目录已在 `.gitignore` 中屏蔽，放个人自拍和私有发型图库完全不会误推 GitHub）：

```bash
hkit init
```

目录结构一目了然：

```text
hairstyle-kit/
├── .env                    # 可选：本项目独立 API Key（已 gitignore）
└── work/                   # 整个目录已 gitignore，放心放个人照片与私有图库
    ├── portrait/           # 👈 放入 1 张自然光、正面清晰自拍（如 me.jpg）
    ├── raw_styles/         # 👈 放入 5–30 张想试戴的发型参考图（jpg/png）
    ├── cleaned/            # 运行 `hkit dedup` 后自动生成（含 manifest.json 与目检拼图）
    └── output/             # 最终交付目录（2K 单图、九宫格对比图、诊断 JSON、2x 选型报告 PNG）
```

> **自拍要求**：自然光正面平视、无过度瘦脸美颜、尽量扎起或别到耳后露出完整脸型。  
> **参考图建议**：至少放入 **5 张发型参考图**，方便档位 B 报告完整输出 **TOP 3 必剪推荐 + 2 款避雷提醒**。

### 3. 一键跑通真实全流程

**最省事跑法（直接传入文件夹，无需手动准备 `manifest.json`）：**

```bash
hkit pipeline \
  --portrait work/portrait \
  --styles work/raw_styles \
  --out work/output \
  --provider ark \
  --gender female \
  --quality 2K \
  --ratio 3:4
```

**推荐生产跑法（先去重清洗、把发型名改成可读中文，再一键出档位 A + 档位 B）：**

```bash
# 1. 自动去重清洗参考图库，并导出目检拼图与 manifest.json
hkit dedup --input work/raw_styles --out work/cleaned

# （可选）打开 work/cleaned/manifest.json，将每款的 title 改为可读中文发型名

# 2. 一键跑通 Seedream 5.5 试发 -> 九宫格拼图 -> 豆包骨相诊断 -> 2x 超清报告
hkit pipeline \
  --portrait work/portrait \
  --styles work/cleaned/manifest.json \
  --out work/output \
  --provider ark \
  --gender female \
  --quality 2K \
  --ratio 3:4 \
  --client "CLIENT-001"
```

> Windows PowerShell 换行请用反引号 `` ` `` 替代 `\`（或直接写成一行），使用 `uv` 时在命令前加 `uv run` 即可；测男士发型把 `--gender female` 改为 `--gender male`；如方舟使用自定义接入点 `ep-xxx`，可通过 `--image-model ep-xxx` 或 `.env` 指定。四个环节（`tryon` / `grid` / `diagnose` / `report`）也均支持单独分步运行。

---

## Open-Core 边界说明：自己折腾 vs 直接用现成服务

为了规避第三方网络参考图的版权风险、同时兼顾开发者学习与普通用户省心需求，本项目采用清晰的 **Open-Core** 划分：

- **开源部分（MIT 协议免费商用/二次开发）**：
  - 全部 CLI 流水线代码、感知去重算法、防漂移/防假人头串扰 Prompt、视觉骨相诊断 Schema、确定性 HTML→Chrome 2x 报告渲染模板，以及 9 张 100% 原创无版权风险的示例图。
- **不想配 Python / 申请 API / 自己洗图库？（C 端懒人直达服务）**：
  - 可直接体验我已整理好**精选亚洲高频实剪母库 + 人工复核**的现成试发服务：
    - **档位 A · 体验避坑包**：16–20 款亚洲高频实剪 2K 真脸图 + 九宫格对比大图（24h 交付）
    - **档位 B · 专属选型报告**：脸型骨相诊断 + 30 款定制试发 + TOP 3 推荐/避雷 + 发色与托尼沟通参数单（48h 1V1 复核交付）
  - 👉 扫描下方微信二维码或添加 **`vincevincevinceJ`**（备注「试发」）
- **美发沙龙 / 造型工作室 / 假发电商合作（B 端定制）**：
  - 支持将你门店的招牌剪发/烫染款式或全店假发 SKU 建为专属私有母库，现场 iPad/Web 30 秒生成顾客本人真脸上头照，直接拉升烫染与假发成单率。
  - 👉 扫描下方微信二维码或添加 **`vincevincevinceJ`**（备注「沙龙合作」）

<p align="center">
  <img src="./assets/wechat_qr.jpg" width="180" alt="微信二维码 - Vince J" /><br/>
  <sub><b>WeChat：</b><code>vincevincevinceJ</code>（添加请备注「试发」或「沙龙合作」）</sub>
</p>

---

## 隐私与合规提醒

1. 请勿向公开仓库提交明星肖像或未经授权的第三方沙龙图库。
2. 如将本工具用于面向客户的试发服务，请务必明示隐私条款并在交付验收后定时彻底删除客户原始自拍与成片（建议 ≤ 7 天）。

## License

MIT License — 详见 [LICENSE](./LICENSE)。
