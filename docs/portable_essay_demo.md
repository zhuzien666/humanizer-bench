# 可迁移示例与独立试用

这一阶段按用户选择优先补使用与复现，不扩大科学实验。目标是让未参与实现、
熟悉 Python 的 macOS／Linux 用户，无需下载模型即可复算真实示例，随后给出
安装与说明反馈。原 README、CLI、registry 不参与这个入口。

## 包中是什么

`scripts/build_portable_essay_demo.py` 从固定接受档案构建离线包，产物写入
`results/portable/<UTC时间戳>/`，构建记录另存 `results/software_portable-bundle-build_*.json`。
固定参考报告为
`results/asap2-text_two-generators_two-detectors_analyzed_20261120-065606-193867.json`；
打包前检查接受记录中的原始摘要/分析哈希，分数、输入和改写仍使用原摘要的预期哈希。

- `START_HERE.md`：安装和运行入口。需要已有 Python3.10+、pip；无 GPU、Git、模型权重需求。
- `wheels/`：离线构建的核心 wheel，无模型依赖；安装到包内 `installed/`。
- `trial.py`、`scripts/`：调用 Python API、验证档案、重算统计量，并与参考比较。
- `data/{qwen,mistral}/`：摘要、原始输入、完整逐条分数、跨检测器共享改写。
- `reference/`：原报告、接受/Gate、语料来源、质量限制与用法；原 Gate 是历史档案。
- `figures/`：原来核验过的两幅 PNG；离线复算无需绘图依赖。
- `bundle.json`：短相对路径、内容哈希、原始来源、固定样本量和参数。
- `TRYOUT.md`、`feedback.template.json`：真实试用步骤和未填写的反馈表。

原始实验摘要保持逐字节不变，其中的旧机器路径作为历史来源记录保留。
分析器新增 `artifacts={case: {scores: ..., input: ...}}` 指定新位置，只改变查找位置，
不改变预期哈希。新分析另记实际路径、文件哈希与分析脚本哈希；无 Git 时提交字段为 null。
不因此重写原实验，也不把历史注册代码 Gate 冒充为新版本的 Gate。

## 实际检查与范围

构建命令（维护者在本仓库运行，始终用项目解释器）：

```sh
/Users/zienzhu/Developer/humanizer-bench/.venv/bin/python scripts/build_portable_essay_demo.py
/Users/zienzhu/Developer/humanizer-bench/.venv/bin/python scripts/check_portable_essay_demo.py <产物zip路径>
```

检查器实际把 zip 解压至 `/private/tmp/` 下含中文、空格的新目录；从另一个工作目录
安装 wheel，并在 `-I -S -B` 条件下复算。禁止读取原仓库文件、任何 socket 操作，
或导入 torch/transformers/datasets/mlx/numpy/nltk，任一尝试都让检查失败。
逐项比较12 cells、8 paired differences、2 generator contrasts；所有点估计、区间
端点和离散字段均检查。浮点允许绝对误差1e-12，计数/字符串/布尔量严格相等。
还故意在复制的输入末尾追加换行，必须产生失败回执，再恢复原字节。

首次实测记录：
`results/software_portable-relocation_20261120-092215-361587.json`。
90个原始来源、720个分数、120条改写通过；630个数值项最大差异0；模型导入、
网络、原仓库读取尝试各0；篡改被拒绝。安装加两次检查共2.29秒，其中完整复算1.93秒。
这是 macOS27.2.1 arm64、Python3.12.15 的作者侧实测，不代表异机或其他操作系统性能。
新分析、摘要和成功/故意失败回执均留在同名 `results/` 子目录。

最终交付包：`results/portable/20261120-092456-755617/humanizer-essay-demo.zip`，
1,808,910字节（约1.81MB），SHA256：
`001983ca5e8620131988ad03d3099b0ef1bf219234c40aa449ebad40a206ae7d`。
其构建记录为 `results/software_portable-bundle-build_20261120-092456-755617.json`，
最终复核为 `results/software_portable-relocation_20261120-092504-086854.json`：
630项仍完全一致，三类禁止操作仍各0次，篡改仍被拒绝。
完整软件测试最后一行实测为 `420 passed in 35.87s`：
`results/software_full-suite_20261120-092450.json`，修改前为409 passed in39.22s。

包附 SHA-256 校验文件，可在手动交付时核验传输；它不是签名或公开发布。
无重生成、重评分、远程发送、公开上传。源数据 CC BY4.0 声明及来源标识随包保留，
不把项目 MIT 许可证覆盖到第三方语料；公开发布前的完整授权核验仍属投稿准备。

## 真正独立试用仍需人来做

不能把这次自动复算写成独立用户反馈，也不由助手代填成功。试用者照
`START_HERE.md` 自行安装，记录首轮错误后再求助，完成找结果、读指标、找逐条分数
三个任务。协议建议20–30分钟，安装卡住15分钟可停止并保留失败。

实际试用者需返回 `feedback.json` 和新的 `trial_receipt.json`，披露作者/AI帮助、
与作者关系和先前参与情况。是否匿名引用由其选择；路径中个人信息可标记后脱敏。
项目随后保存原反馈、对应文档修改及必要的定向重试，才可报告独立使用情况。
目前无人被联系，未收到真实反馈；Linux、Windows和其他Python版本也未实测。

科学结论仍限定在单题、30份人类作文和质量受限改写：复算一致不代表语料无偏、
改写保义或模型排序普适。此轮改善的是证据可复用性与使用入口。

## 2026-11-21回传与修订

上文“尚未收到反馈”为准备阶段的历史状态。现在已收到一次外部用户发起/监督、
Codex实际执行的回传，完整记录见 `docs/external_codex_trial_report.md` 和
`results/usability/external-codex-20261121/review.json`。外部Linux执行环境通过
原有容差；不能据此推断物理电脑宿主系统或宣称完全隔离。

按人类提出的可读性问题，新摘要在比例旁显示实际计数，并增加中英解释和本组
数字示例。新包为 `results/portable/20261121-200424-844356/humanizer-essay-demo.zip`；
原始受试包仍保留。新包已在作者侧通过隔离复核，统计值不变；尚无人类复评新版。
对应记录为 `results/software_portable-relocation_20261121-200458-551900.json`。
