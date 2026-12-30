
with open("aegis/dashboard/index.html", "r", encoding="utf-8") as f:
    text = f.read()

text = text.replace("${rulesList}\n                    </ul>", "${rulesList}\n                    </ul>\n                    ${candHtml}")

with open("aegis/dashboard/index.html", "w", encoding="utf-8") as f:
    f.write(text)

