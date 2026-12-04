# 亚马逊汽配标题改写与卖点生成规范

## 一、标题核心结构

亚马逊汽配产品标题分为两段输出:

1. **标题 (适配段)**: `For + 品牌 + For + 车型 + 年份`
   - 严格上限: **不超过 45 个字符 (含空格)**。
   - 每个品牌和车型前统一加 `For` (首字母大写)；若品牌为 `Mercedes-Benz`，删除 `Mercedes-` 只保留 `Benz`。
   - **连续年份自动压缩**: 若原标题列出连续年份 (如 `2017 2018 2019` 或 `2017, 2018, 2019`), 统一压缩为 `2017-2019`。
2. **短标题 (产品段)**: `产品名称类型 + OE号`
   - 严格上限: **不超过 75 个字符 (含空格)**。
   - 若原标题包含多个 OE 号, 全部保留并以空格隔开; 若无 OE 号, 不写 OE 号。
   - 去除原标题中重复堆砌的同义词, 只保留核心、准确的产品名称类型。

## 二、多车型与超长顺延规则

- 原标题中出现的所有适配车型与年份**全部保留**, 不随意删减。
- 当适配段超过 **45 字符** 时, 按完整的 `For + 车型 + 年份` 单元拆分 (共享同一组年份的多个相邻车型保持在一起), 将放不下的后续适配车型自动顺延放到**短标题最前面**, 后接 `产品名称类型 + OE号`。

## 三、卖点生成规则 (固定 3 条 + 违禁词禁令)

每次改写标题后, 同步生成 **3 条英文卖点** (只生成 3 条, 不多不少):

1. **第 1 条**: 修改好的全部标题 (`<标题> <短标题>` 原样拼接)。
2. **第 2 条**: 该汽配物品的核心功能作用与适配特点（严禁出现耐用材质、ABS材质、塑料、金属等材质类描述）。
3. **第 3 条**: 该汽配物品的核心功能作用与原位直接替换安装特点。
4. **卖点车型前缀硬性规定**: 卖点第 1、2、3 条中，只要出现任何汽车品牌或车型名，前面**必须加上 `For`**（如 `For Benz For C300`，严禁直接写 `Fits C300` 或裸写 `C300`）。

### 严禁出现的违禁词与极限夸大词

卖点必须客观平实, 严禁出现以下词汇及同类夸大表述 (脚本会自动拦截):

- **完美类**: `perfect`, `perfectly`, `flawless`, `flawlessly` (完美)
- **高性能/高标准类**: `high performance`, `high standard`, `highest standard`, `strict standard`, `superior` (高性能、高标准)
- **极限/承诺/侵权风险类**: `best`, `ultimate`, `top quality`, `premium`, `100%`, `guaranteed`, `warranty`, `genuine`, `authentic` (最佳、顶级、质保、原厂正品等)
- **灯类产品专属禁用词 (标题/短标题/卖点全部删除)**: 凡涉及车灯、大灯、尾灯、雾灯、转向灯、日行灯、灯泡等灯类产品, 必须删除 `LED`、`RGB`、`RGBW`、`Animation`、`Animated`、`动画` 等词。

## 四、标准示例

- **原标题**: `Coolant Expansion Tank for Toyotaes for Corolla 16475-51010 RadiatorCap Radiator Tank Cap Cooling Radiator Cap Radiator Cover Coolant Cap`
- **标题 (22/45)**: `For Toyota For Corolla`
- **短标题 (38/75)**: `Coolant Expansion Tank Cap 16475-51010`
- **卖点 (3 条)**:
  1. `For Toyota For Corolla Coolant Expansion Tank Cap 16475-51010`
  2. `Heat-Resistant & Tight Seal: Made from durable heat-resistant plastic with a snug sealing structure to help prevent coolant leakage under daily engine bay heat and pressure.`
  3. `Direct Replacement & Easy Installation: Built to match part number 16475-51010 for straightforward twist-on replacement with no modification needed, helping maintain steady cooling system pressure.`
