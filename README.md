# EML Reader

[Русский](#ru) · [English](#en) · [Скачать EXE / Download EXE](https://github.com/superyurik/eml_Reader/raw/refs/heads/main/portable/EML%20Reader.exe)

<a id="ru"></a>
## Русский

**EML Reader** открывает сохранённые письма `.eml` в Windows 10/11 x64. Интерфейс на русском языке. Для чтения писем, печати и создания документов не нужны почтовый аккаунт, Python или Microsoft Office.

### Первый запуск

1. Скачайте [EML Reader.exe](https://github.com/superyurik/eml_Reader/raw/refs/heads/main/portable/EML%20Reader.exe) в папку, где у вас есть право записи. При скачивании ZIP сначала распакуйте архив и откройте папку `portable`.
2. Запустите EXE двойным щелчком. При запуске программа распаковывает библиотеки во временный каталог Windows, поэтому окно может появиться с задержкой.
3. Нажмите **Открыть…** или перетащите файл на окно. Можно также выбрать EXE через пункт Windows **Открыть с помощью**. Пример запуска из PowerShell приведён ниже.

```powershell
& ".\EML Reader.exe" "D:\Почта\Заказ.eml"
```

### Чтение и копирование

Вкладка **Письмо** показывает тему, отправителя, получателей, копии, адрес для ответа, дату, названия вложений и текст, если эти данные есть в файле. **Все заголовки** показывает также служебные поля, включая повторяющиеся заголовки Received.

- Выделите текст мышью и нажмите **Ctrl+C**. Для выделения всего содержимого активной вкладки нажмите **Ctrl+A**.
- Меню **Копировать** позволяет получить всё письмо (заголовки и текст), только текст, все заголовки или значение отдельного поля.
- Для служебных полей выберите **Копировать → Отдельный заголовок**. В меню видна начальная часть значения, в буфер попадёт полное значение. Копируется декодированный текст, без двоичного содержимого вложений.

### Вложения и изображения

Откройте вкладку **Вложения**. В скобках указано количество файлов, включая встроенные изображения. У каждого файла видны имя и размер.

1. Дважды щёлкните файл или выберите его и нажмите **Открыть**. После подтверждения Windows откроет временную копию в связанной программе. Делайте это только для писем от доверенных отправителей. Для распространённых документов, архивов, медиа и изображений доступно открытие. Остальные типы можно сохранить.
2. Чтобы оставить копию на диске, выберите файл, нажмите **Сохранить в папку…** и укажите папку. Изменения временной копии в письмо не переносятся.
3. **Сохранить все…** выгружает в выбранную папку все файлы, включая логотипы. Если имя занято, программа добавляет номер, например `счёт (2).pdf`. Исходные файлы остаются без изменений.

Логотипы и другие растровые изображения, встроенные в HTML-письмо через Content-ID или Content-Location, отображаются в письме, при печати, в PDF и DOCX. Для анимированного GIF отображается первый кадр. При сохранении вложения сохраняется исходный GIF.

### Печать и документы

| Действие | Как пользоваться |
| --- | --- |
| Открыть файл | **Ctrl+O** |
| Предпросмотр | **Ctrl+Shift+P** открывает разбивку на страницы и масштабирование |
| Печать | **Ctrl+P** открывает выбор принтера и параметров печати |
| PDF | Нажмите **PDF**, выберите имя и папку для сохранения печатного представления |
| Word | Нажмите **Word** и сохраните редактируемый файл **.docx** с темой, основными полями и текстом |

Печать и экспорт используют вкладку «Письмо», даже если открыты служебные заголовки. Проверьте расположение таблиц и длинных строк в предпросмотре. Для сохранения исходного оформления и всех MIME-частей храните оригинал EML.

### Настройки и история

Рядом с EXE автоматически создаётся `settings.json` в UTF-8. В нём хранятся размер и положение окна и абсолютные пути к последним **15** успешно открытым файлам. Щёлкните имя слева, чтобы открыть письмо, или наведите указатель, чтобы узнать путь. Повторное открытие перемещает запись наверх.

**Очистить историю** удаляет список путей и сохраняет сами письма. Перед передачей папки другому человеку очистите историю. Для полного сброса закройте программу и удалите `settings.json`. Для обновления замените только EXE.

### Ограничения и устранение проблем

- Для MIME-писем предпочтение отдаётся HTML с базовым форматированием. Скрипты и стили удаляются. Внешние изображения не загружаются. Для отсутствующих и неподдерживаемых изображений выводится описание или пометка. Документы из вложений сохраняйте отдельно.
- При отсутствии кодировки программа пробует UTF-8 и Windows-1251. Для повреждённых и зашифрованных писем корректное отображение не гарантируется.
- Если история не сохраняется, перенесите EXE в доступную для записи папку. Если письмо перемещено, откройте его по новому пути. Если не удаётся перезаписать документ, закройте его в другой программе.
- EXE без цифровой подписи. Для проверки файла сравните SHA-256 с указанным ниже. Инструкция по сборке находится в конце страницы.

<a id="en"></a>
## English

**EML Reader** is a portable viewer for saved `.eml` messages on Windows 10/11 x64. The interface is in Russian. Reading, printing and exporting messages work without a mail account, Python installation or Microsoft Office.

### Getting started

1. Download [EML Reader.exe](https://github.com/superyurik/eml_Reader/raw/refs/heads/main/portable/EML%20Reader.exe) to a writable folder. If you downloaded the repository ZIP, extract it and open the `portable` folder.
2. Double-click the executable. Allow a few seconds for the bundled libraries to unpack into the Windows temporary directory.
3. Click **Открыть…** (Open), drag an EML file into the window or select the executable in Windows **Open with**. To open a specific file from PowerShell, run the following command.

```powershell
& ".\EML Reader.exe" "D:\Mail\Order.eml"
```

### Reading and copying

**Письмо** (Message) displays the subject, sender, recipients, Cc, Bcc, Reply-To, date, attachment names and body when available. **Все заголовки** (All headers) includes technical fields and repeated headers such as Received.

- Select text and press **Ctrl+C**. Press **Ctrl+A** to select the current tab's contents.
- Choose **Копировать** (Copy) to copy the entire message (headers and body), the body, all headers or a specific field.
- **Отдельный заголовок** (Individual header) lists each header with a short preview. Selecting one copies its full decoded value. Binary attachments are excluded.

### Attachments and inline images

The **Вложения** (Attachments) tab shows a file count, names and sizes. Embedded images appear at the end of the list.

1. Double-click an item or select **Открыть** (Open). Confirm only if you trust the sender. Windows opens a temporary copy in the associated application. Common document, archive, media and image formats support direct opening. Other types are available for saving only.
2. Select a file and click **Сохранить в папку…** (Save to folder) to keep a copy. Changes to a temporary copy do not update the original message.
3. Click **Сохранить все…** (Save all) and choose a destination to extract every file, including embedded logos. Existing files are preserved. Duplicate names receive a number such as `invoice (2).pdf`.

Embedded raster images referenced by Content-ID or Content-Location appear in the message, print preview, printouts, PDF and DOCX. Animated GIFs display their first frame. Saving the attachment preserves the original GIF.

### Printing and exporting

| Control | Action |
| --- | --- |
| Открыть… · Ctrl+O | Browse for a message |
| Предпросмотр · Ctrl+Shift+P | Preview pages and adjust zoom |
| Печать · Ctrl+P | Choose a printer and print settings |
| PDF | Save the print layout as a PDF |
| Word | Save an editable DOCX with the subject, main fields and plain body text |

Print and export always use the message view, even when the headers tab is active. Check wide tables and long lines in print preview. Keep the original EML to retain all MIME parts and original formatting.

### Local settings and recent files

The application writes `settings.json` in UTF-8 beside the executable. It stores the window position and size and absolute paths to the **15** most recently opened files. Hover over an entry to see its path. Click to reopen it and move it to the top.

**Очистить историю** (Clear history) removes saved paths and leaves message files intact. Clear the history before sharing the folder. To reset all settings, close the program and delete `settings.json`. To update, replace only the EXE.

### Limitations and troubleshooting

- The viewer prefers HTML over plain text in multipart messages. It preserves basic formatting and removes scripts and styles. Remote images are never fetched. Missing or unsupported images appear as alternative text or placeholders. Save attached documents separately.
- If the charset is missing, the reader tries UTF-8 and Windows-1251. Damaged or encrypted messages may display incorrectly.
- If settings do not persist, move the EXE to a writable folder. Reopen moved messages from their new location. If an export fails, close any application holding the destination file open.
- The executable is unsigned. You can check its SHA-256 below.

## Проверка файла / Verify the binary

```powershell
Get-FileHash ".\portable\EML Reader.exe" -Algorithm SHA256
```

`879267696146599863DA7960F832CB5B6003A66DDD26A7106507F5E7B61CF423`

## Сборка из исходников / Build from source

В корне проекта откройте PowerShell. Используйте Python 3.12 x64 для Windows. Команды создают отдельное окружение, устанавливают зависимости, выполняют тесты и собирают `dist\EML Reader.exe`. Для запуска без сборки используйте последнюю команду.

Open PowerShell in the repository root with Windows Python 3.12 x64 installed. These commands create a virtual environment, install dependencies, run tests and build `dist\EML Reader.exe`. The final command runs the source directly.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest -v test_reader
.\build.ps1
.\.venv\Scripts\python.exe reader.py
```

| Файл / File | Назначение / Purpose |
| --- | --- |
| reader.py | Окно, история, печать и PDF / UI, history, printing and PDF |
| maildata.py | MIME, фильтрация HTML, настройки и Word / MIME, HTML filtering, settings and Word |
| test_reader.py | Проверки на синтетических письмах / Tests using synthetic messages |
| build.ps1 | Сборка одного EXE / PyInstaller single-file build |

[Лицензия / License — GNU GPL v3](LICENSE)
