# CATS 远程证明演示

基于软件 TPM（swtpm）与 tpm2-tools 的本地连续远程证明演示：度量清单、运行时事件日志、SLSA 风格 provenance、TPM quote，以及验证侧策略与信任评分。

**仓库**：<https://github.com/wyyy1218/cats-attestation>

## 系统要求

- Linux（Debian/Ubuntu 已验证）
- `swtpm`、`swtpm-tools`、`tpm2-tools`
- Python 3，以及 `pyyaml`、`flask`、`matplotlib`、`rich` 等（见 `scripts/install_deps.sh`）

## 克隆与首次运行

```bash
git clone https://github.com/wyyy1218/cats-attestation.git
cd cats-attestation
./scripts/install_deps.sh
./scripts/init_all.sh
./scripts/run_normal.sh
```

`init_all` 会启动 swtpm 并初始化 AK 密钥；`run_normal` 会重新生成事件日志、证据包并写入 `results/normal.json`。

跑完全部篡改/重放场景：

```bash
./scripts/run_all.sh
```

## 勿提交到 Git 的目录

以下路径由 `.gitignore` 排除，需在本地通过脚本生成，**不要**手动加入版本库：

| 路径 | 说明 |
|------|------|
| `swtpm-state/` | 软件 TPM 持久化状态 |
| `keys/` | TPM AK/EK 上下文与证书 |
| `.tpm_env` | 本机 TPM 环境变量 |
| `evidence/` | quote、nonce、证据包等运行输出 |
| `runtime/event_log.jsonl` | 运行时事件日志（场景脚本会重建） |
| `figures/`、`results/summary.md` | 由汇总脚本生成 |

仓库内已包含 `results/*.json`（6 个场景的预置验证结果），克隆后可直接用 CLI/Web 看板浏览，无需先跑 TPM。

## 目录说明

| 路径 | 作用 |
|------|------|
| `attester/` | 侧信道度量、PCR 扩展、quote、打包 `evidence_bundle.json` |
| `verifier/` | 证据包校验（Python 包，`python3 -m verifier.*`） |
| `baseline/` | 可信文件清单 |
| `runtime/` | 事件日志 JSONL |
| `supply_chain/` | provenance 生成与样例 |
| `policy/` | 策略 YAML |
| `relying_party/` | Web 看板与终端展示 |
| `scripts/` | swtpm 启停、密钥初始化、正常/篡改/重放场景 |
| `results/` | 各场景验证输出 JSON；汇总脚本可生成 `summary.md` 与图表 |

## 运行前说明

**所有 `python3 -m verifier.…` 命令均须在仓库根目录**（包含 `verifier/`、`policy/` 的目录）下执行。

## 初始化 TPM 与密钥

```bash
./scripts/start_swtpm.sh
./scripts/init_tpm_keys.sh
```

或一键：

```bash
./scripts/init_all.sh
```

## 验证证据包

```bash
python3 -m verifier.verify_bundle \
  --bundle evidence/evidence_bundle.json \
  --policy policy/policy.yaml \
  --out results/out.json
```

其他子模块：`python3 -m verifier.verify_manifest`、`python3 -m verifier.verify_event_log`（参数见各模块 `argparse`）。

## 结果汇总与图表

```bash
python3 results/generate_summary_and_figures.py
```

会生成 `results/summary.md` 与 `figures/*.png`（二者已在 `.gitignore` 中）。

## 依赖方界面

- **终端**（需 `rich`）：

  ```bash
  python3 relying_party/cli.py --result results/normal.json
  ```

- **Web 看板**（仓库根目录）：

  ```bash
  python3 relying_party/app.py
  ```

  浏览器访问 `http://127.0.0.1:5000`。
