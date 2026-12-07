# hairstyle-kit — 车间协作与开发纪律

- **档位**：`tier: L1`（公开 Open-Core CLI 工具；若未来升级为公网多用户 Web/SaaS 商业部署，必须先升级为 `L2` 并过 `D:\brain\ops\dev-discipline.md` §三 ICU 生产门禁）
- **定位**：AI 真脸试发与骨相选型报告 Open-Core 开源 CLI（`hkit`），兼作个人 AI 自媒体开源杠杆入口与 C 端托管 / B 端沙龙定制引流引擎
- **架构决策**：本车间不存决策理由，重大取舍记入 `D:\brain\decisions/0016-hairstyle-kit-open-core.md`

## 动工与验收纪律（自动生效）
1. **先对齐再写代码**：动工前澄清需求、区分探索项与确定项，确认可执行验收标准。
2. **不变量优先**：共享契约（`manifest.json` / `diagnosis.json` Schema-First）、入口/业务/外部 Provider 解耦、无状态 CLI 形态、外部 HTTP/浏览器调用必设 `timeout`、严格守住 Open-Core 版权边界（严禁将第三方 Pinterest 假人头母库或客户自拍提交到公开仓）。
3. **验证与防撒谎**：核心闭环配自动化回归测试（`tests/test_pipeline.py`），改完跑绿再小步 commit；重大改动收尾扫三条对账（CLI→代码、README→真实参数与模型 ID、`.env.example`→`config.py`）。
4. **安全与复现底线**：严禁硬编码/提交密钥（`.env` / `work/` / `output/` / `private_library/` 必须保持在 `.gitignore`），严禁跨车间 import，严格维护 `uv.lock` 与双语 `README` 跑通判据。
5. **弹性原则**：具体模型 ID（如火山方舟 Seedream / 豆包视觉版本）与模板样式属时代启发值，可按官方最新版本迭代更新，完整规约见 `D:\brain\ops\dev-discipline.md`。

## 验证命令
```bash
uv run --with pytest pytest -v
uv run hkit doctor
```
