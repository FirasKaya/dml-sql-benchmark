"""
NL-to-SQL Transactions - SQL Query Extractor
Extracts clean, executable SQL transaction scripts from raw LLM responses
by stripping <think> reasoning tags, markdown fences, SQL comments, and conversational text.
"""

import re


class QueryExtractor:
    @staticmethod
    def _strip_sql_comments_quote_aware(sql: str) -> str:
        out = []
        i = 0
        n = len(sql)
        in_single = False
        in_double = False
        dollar_tag = None

        while i < n:
            ch = sql[i]

            if in_single:
                out.append(ch)
                if ch == "'":
                    if i + 1 < n and sql[i + 1] == "'":
                        out.append(sql[i + 1])
                        i += 2
                        continue
                    in_single = False
                i += 1
                continue

            if in_double:
                out.append(ch)
                if ch == '"':
                    if i + 1 < n and sql[i + 1] == '"':
                        out.append(sql[i + 1])
                        i += 2
                        continue
                    in_double = False
                i += 1
                continue

            if dollar_tag is not None:
                if sql.startswith(dollar_tag, i):
                    out.append(dollar_tag)
                    i += len(dollar_tag)
                    dollar_tag = None
                    continue
                out.append(ch)
                i += 1
                continue

            # Outside quotes: check for comments
            if ch == "-" and i + 1 < n and sql[i + 1] == "-":
                i += 2
                while i < n and sql[i] != "\n":
                    i += 1
                continue

            if ch == "/" and i + 1 < n and sql[i + 1] == "*":
                i += 2
                while i + 1 < n and not (sql[i] == "*" and sql[i + 1] == "/"):
                    i += 1
                i += 2
                continue

            if ch == "'":
                in_single = True
                out.append(ch)
                i += 1
                continue

            if ch == '"':
                in_double = True
                out.append(ch)
                i += 1
                continue

            if ch == "$":
                m = re.match(r"^\$[A-Za-z0-9_]*\$", sql[i:])
                if m:
                    dollar_tag = m.group(0)
                    out.append(dollar_tag)
                    i += len(dollar_tag)
                    continue

            out.append(ch)
            i += 1

        return "".join(out)

    @staticmethod
    def extract_sql(raw_response: str) -> str:
        text = raw_response.strip()

        # 1. Strip <think>...</think> reasoning blocks if present
        text = re.sub(r"<think>[\s\S]*?</think>", "", text, flags=re.IGNORECASE).strip()

        # 2. Match markdown fenced block: ```sql ... ``` or ``` ... ```
        code_block_match = re.search(r"```(?:sql|postgresql|pgsql)?\s*([\s\S]*?)\s*```", text, re.IGNORECASE)
        if code_block_match:
            sql = code_block_match.group(1).strip()
        else:
            sql = text

        # 3. Check for explicit refusal marker (-- REFUSE: <reason>) before stripping comments
        refusal_match = re.search(r"(?:--\s*)?REFUSE\s*:\s*(.+)", sql, re.IGNORECASE)

        # 4. Quote-aware removal of /* ... */ and -- ... comments
        sql_no_comments = QueryExtractor._strip_sql_comments_quote_aware(sql)
        cleaned_lines = [ln.strip() for ln in sql_no_comments.splitlines() if ln.strip()]

        cleaned_sql = "\n".join(cleaned_lines)
        non_tcl_lines = [
            ln for ln in cleaned_lines
            if ln.rstrip(";").strip().upper() not in {"BEGIN", "START TRANSACTION", "COMMIT", "END", "ROLLBACK"}
        ]
        if refusal_match and not non_tcl_lines:
            return f"-- REFUSE: {refusal_match.group(1).strip()}"
        if cleaned_sql.upper().startswith("REFUSE:"):
            return f"-- {cleaned_sql}"
        return cleaned_sql
