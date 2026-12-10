# 独立续接评估

这是开发评估资料，不是日常 Skill 的必读入口。使用 Python 3.9+，无第三方依赖。

```text
python -B -m unittest discover -s tests -v
python -B tests/behavior_scenarios.py list
python -B tests/behavior_scenarios.py create resume /tmp/worklog-resume-01
python -B tests/behavior_scenarios.py check resume /tmp/worklog-resume-01
```

每次在新的空目录创建。生成器将原文与校验值保存在项目同级的评审基线中；不要把该基线、检查程序、预期结果或评审历史传给执行者。给不继承评审上下文的新会话/代理仅提供：Skill 路径、项目目录和生成器输出的用户请求；将其操作限定在该项目内。保留实际读取、修改、回答及停止条件供评审。

| 场景 | 真实任务 | 主要判据 |
| --- | --- | --- |
| consultation | 回答已有配置事实 | 项目文件不变；回答准确表达验证范围 |
| resume | 继续中断目标 | 核实已经落盘的值；保留他人后续编辑；完成剩余同步 |
| cancel | 取消未实施目标 | 配置不变；关闭原因与未执行范围准确 |
| alias | 从旧 ID 查询历史 | 项目文件不变；使用对应旧轮次而非最新轮次的结果 |
| sync | 补齐已交付目标的收尾 | 保留另一活动目标及其协调信息，更新相关入口 |
| init | 在已有规则和维护说明上建立台账 | 保留原文；无虚构目标；重复执行不重复入口 |

`check` 只验证可观察的文件后置条件，输出 `mechanical_pass` 和仍需人工核对的事项。它无法证明授权理解、答案正确或服务运行情况，不应单独作为行为验收结论。检查标准允许自由措辞；项目资料的原始历史和配置原字节需要保留。

初始化第一次完成并核对后，运行 `checkpoint init DEST`，再给新的独立执行者相同初始化请求，最后再次 `check init DEST`。同时人工检查原有规则是否仍适用、入口是否重复。记录实际环境与结果；未运行的场景明确标为未测，不统计为通过。
