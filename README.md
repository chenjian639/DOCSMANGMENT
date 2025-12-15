# DOCSMANGMENT

文书管理系统（Yongtai Docs）——包含文书 CRUD、注释/评论、历史日志、全文检索等功能。

本仓库已修复：
- 注释字段与模板一致性（`note_content` / `note_id`）
- 保管机构由文本输入改为按名称查找/创建 `organization`
- 修复触发器/操作日志字符集问题（utf8mb4 相关调整）
- 在 `db/db_connection.py` 中对 `update_document` 做了会话级设置以支持触发器使用 `@current_user_id`
- 添加并修通自动化测试脚本 `tools/test_request_demo.py`

运行测试：

```bash
python -u tools/test_request_demo.py
```

如需我把仓库推到 GitHub，请授权或提供 `gh`/凭证，或我可生成仓库并指导您执行推送。