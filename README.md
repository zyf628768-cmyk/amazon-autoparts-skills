# 亚马逊汽配运营 Skills 仓库 (3 个独立技能)

本仓库采用标准 GitHub Agent Skills 目录结构，内置 **3 个完全独立的 Skill**，支持在**豆包电脑版**及其他兼容 `SKILL.md` 规范的 AI 软件中一次性安装全部技能，或按需单独安装某一个技能。

## 包含的 3 个 Skill

| Skill 目录名 | 中文名称 | 核心能力 |
|---|---|---|
| `amazon-title-optimizer` | 亚马逊标题优化 | 自动改写为两段式合规标题（标题 ≤45 字符、短标题 ≤75 字符，多车型/OE 号全保留并自动顺延），并同步生成 3 条英文卖点（第 1 条为完整改后标题，后 2 条为物品核心特点） |
| `amazon-price-calculator` | 亚马逊价格生成 | 支持北美（15% 手续费）与欧洲（30% 手续费）多站点利润核算，自动评估采集原价并反推 200-250 RMB 净利的 `.99` 建议售价 |
| `shipping-route-calculator` | 物流运费计算 | 内置云途/中国邮政全部 36 个渠道、1,998 条费率与偏远邮编库（纯 Python 标准库零依赖），输入地址/邮编和包裹信息自动输出最优 3 条路线与精确运费 |

## 管理员发布到 GitHub（推荐私有仓库）

> **隐私提示**：仓库包含公司内部物流报价和定价策略，强烈建议在 GitHub 创建 **Private（私有）** 仓库，仅授权内部员工访问。

```bash
cd amazon-autoparts-skills-repo
git init
git add .
git commit -m "init: 3 amazon autoparts skills"
git branch -M main
git remote add origin https://github.com/<你的用户名或组织>/<仓库名>.git
git push -u origin main
```

## 员工安装方式

### 一次性安装全部 3 个 Skill

```bash
npx skills add <你的用户名或组织>/<仓库名>
```

### 按需单独安装某一个 Skill

```bash
npx skills add <你的用户名或组织>/<仓库名> --skill amazon-title-optimizer
npx skills add <你的用户名或组织>/<仓库名> --skill amazon-price-calculator
npx skills add <你的用户名或组织>/<仓库名> --skill shipping-route-calculator
```

> 若使用豆包工作客户端本地上传，也可直接将 `skills/` 下对应的单个子文件夹打包上传，或由企业管理员在后台统一分发。

## 后续维护

- **修改汇率 / 手续费 / 目标利润**：编辑 `skills/amazon-price-calculator/assets/pricing_config.json` 并推送。
- **更新货代新版 Excel 报价表**：运行以下命令更新 JSON 数据并推送到 GitHub：

```bash
pip install openpyxl
python3 skills/shipping-route-calculator/scripts/update_rates.py 新版报价表.xlsx
git add skills/shipping-route-calculator/assets/
git commit -m "chore: update shipping rates"
git push
```
