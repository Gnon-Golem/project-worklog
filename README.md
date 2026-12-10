# project-worklog · 项目工作台账

用 Markdown 保存长期项目的工作停点、证据和恢复条件。已知目标时直接读工作页顶部。要找活动工作看 `STATUS.md`，了解现行用法看专题维护页，追查历史看 `logs/INDEX.md`。

## 工作怎样归档

新建默认使用 `logs/<稳定业务主题>/<主工作ID>/工作.md`。一个独立目标占索引一行。同一目标下的对照、正式实施和回退各记一轮。关闭后继续使用原路径，旧 ID 可以作为别名查回原轮次。已有平铺项目沿用索引中的实际路径。

普通咨询直接答复。新的可复用结论补入已有目标或专题。关闭工作前只读顶部核对交付、证据、未验范围和下一步。完整布局与模板见[技能入口](SKILL.md#默认布局)。

## 安装与使用

将 `SKILL.md`、`agents/`、`assets/`、`references/` 和 `scripts/` 放入同一个名为 `project-worklog` 的技能目录。个人安装可放在 `~/.agents/skills/project-worklog/`，项目共享可放在 `<项目根目录>/.agents/skills/project-worklog/`。已有安装沿用实际加载位置并同步完整内容。技能采用显式调用：新会话需要完整协议时，通过选择器或 `$project-worklog` 加载；项目已采用台账不等于技能已自动加载。

- **首次建立**　“用 $project-worklog 为这个项目建立台账，按项目的实际业务主题组织。”
- **继续已有工作**　“用 $project-worklog 接续这个旧 ID 的任务，先确定最后停点。”
- **结构体检**　“用 $project-worklog 只读检查索引、活动状态和任务入口。”

[事件与恢复协议](references/continuation-protocol.md) · [新建、迁移与结构检查](references/migration-validation.md) · [Git 保存边界](references/git-workflow.md)

开发验证：`python -B -m unittest discover -s tests -v`；独立续接场景见[评估说明](tests/behavior.md)。日常使用无需安装 `tests/`。
