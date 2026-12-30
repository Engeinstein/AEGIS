
with open('aegis/dashboard/index.html', 'r', encoding='utf-8') as f:
    text = f.read()
import re
text = re.sub(r'                    </ul>\n                  </div>\n                </div>', r'                    </ul>\n                    \n                  </div>\n                </div>', text)
with open('aegis/dashboard/index.html', 'w', encoding='utf-8') as f:
    f.write(text)

