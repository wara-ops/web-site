import json
import re

ENTRY_TEMPLATE = '<div class="bg-surface-container-lowest rounded-lg p-6 border border-outline-variant flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 hover:border-primary-container transition-all"><div class="flex-1"><h4 class="font-body-md font-bold text-on-surface">__TITLE__</h4><p class="font-body-sm text-on-surface-variant">__AUTHOR__</p><p class="font-body-sm text-on-surface-variant italic mt-2">__WHERE__</p><div class="flex items-center gap-2 mt-3"><span class="text-[10px] font-bold px-2 py-0.5 bg-surface-container text-on-surface-variant rounded uppercase tracking-wider">__AFFILIATION__</span><span class="text-[10px] font-bold text-on-surface-variant uppercase tracking-wider">__DATE__</span></div></div>__DOWNLOAD__</div>'
ENTRY_DOWNLOAD = '<a class="inline-flex items-center text-primary-container font-bold hover:underline whitespace-nowrap" href="__DOWNLOAD__"><span class="material-symbols-outlined mr-1 text-[18px]">download</span> Download Report</a>'

def create_entry(data : dict) -> str:
    title = data.get("title", "")
    if title == "":
        return ""

    author = data.get("author", "")
    if author == "":
        return ""

    where = data.get("where", "")
    if where == "":
        return ""

    affiliation = data.get("affiliation") or "Lund University"

    year = data.get("year", 0)
    if year <= 0:
        return ""

    month = data.get("month", "")

    download = data.get("download", "")


    entry = ENTRY_TEMPLATE.replace("__TITLE__", title)
    entry = entry.replace("__AUTHOR__", author)
    entry = entry.replace("__WHERE__", where)
    entry = entry.replace("__AFFILIATION__", affiliation)

    if month != "":
        month = f"{month} {year}"
    else:
        month = f"{year}"

    entry = entry.replace("__DATE__", month)

    if download:
        download = ENTRY_DOWNLOAD.replace("__DOWNLOAD__", download)

    entry = entry.replace("__DOWNLOAD__", download)

    return entry

HIDDEN_ATTRS = 'style="display: none;" data-x-show="expandedPublications"'

def set_publication_visibility(entry : str, hidden : bool) -> str:
    entry = entry.replace(f' {HIDDEN_ATTRS}', '')

    if not hidden:
        return entry

    start = entry.find('<div')
    if start == -1:
        return entry

    end = entry.find('>', start)
    if end == -1:
        return entry

    return f"{entry[:end].rstrip()} {HIDDEN_ATTRS}{entry[end:]}"

def get_pub_date(s : str) -> str:
    pub_date = re.findall(r'.*\>([^ ]*)?\s*(\d{4})\<\/span.*', s)
    if not pub_date:
        return ""

    pub_date = pub_date[0]
    if len(pub_date) == 1:
        return f"{pub_date}"

    if len(pub_date) != 2:
        return ""

    year = pub_date[1]
    if pub_date[0] == '':
        return f"{year}.13"

    match pub_date[0][0:3].lower():
        case "jan": month = 1
        case "feb": month = 2
        case "mar": month = 3
        case "apr": month = 4
        case "may": month = 5
        case "jun": month = 6
        case "jul": month = 7
        case "aug": month = 8
        case "sep": month = 9
        case "oct": month = 10
        case "nov": month = 11
        case "dec": month = 12
        case _ : raise Exception(f"Failed to get month from {pub_date}")


    pub_date = f"{year}.{month:02}"

    return pub_date


def bin_insert(pubs: list, pub_date: str, data : str) -> list:
    b = len(pubs)
    if b == 0:
        pubs = [(pub_date, data)]
        return pubs

    a = 0
    while a < b:
        mid = (a + b) // 2
        d, x = pubs[mid]
        if d <= pub_date:
            a = mid+1
        else:
            b = mid

    pubs.insert(a, (pub_date, data))

    return pubs

if __name__ == '__main__':
    with open("publication_list.json", "r") as f:
        data = json.load(f)

    with open("index.html", "r") as f:
        index = f.read()

    pub_start = 1000000000
    pub_end = -1

    idx = 0
    pubs = []
    current_pub = None
    splitted_html = index.split("\n")
    for line in splitted_html:
        idx += 1
        if not line.strip():
            continue

        # print(line)

        if '<!-- Publication end -->' in line:
            pub_end = idx

            if current_pub:
                pub_date = get_pub_date(current_pub)
                if pub_date == "":
                    raise Exception(f"Failed to get publish date {current_pub}")
                pubs = bin_insert(pubs, pub_date, current_pub)

            break

        if '<!-- Publication -->' in line:
            pub_start = min(pub_start, idx)

            # raise Exception(f"First publication on index {idx}")

            if current_pub is None:
                current_pub = ""

            # raise Exception(f"First publication on index {current_pub}")

            if current_pub:
                # raise Exception(f"First publication on index {current_pub}")
                pub_date = get_pub_date(current_pub)

                if pub_date == "":
                    raise Exception(f"Failed to get publish date {current_pub}")

                print(pub_date)
                # raise Exception(f"First publication on index {current_pub}")
                pubs = bin_insert(pubs, pub_date, current_pub)
                current_pub = ""

            continue

        if current_pub is None:
            continue

        current_pub = f"{current_pub}\n{line}"


    print(f"There are {len(pubs)} publications")


    for item in data:
        # already inserted
        duplicate = None

        for _, entry in pubs:
            if item["title"] in entry:
                duplicate = entry
                print(f'Already inserted: \"{item["title"]}\"')

        if duplicate is not None:
            continue

        s = create_entry(item)

        # raise Exception(s)

        if s == "":
            raise Exception(f"Failed to create entry for {item}")


        pub_date = get_pub_date(s)
        if pub_date == "":
            raise Exception(f"Failed to get publish date {s}")

        print(f"Adding item on date {pub_date}")
        pubs = bin_insert(pubs, pub_date, s)

    print(f"There are {len(pubs)} publications")


    formatted_output = []
    for i, (pub_date, item) in enumerate(reversed(pubs)):
        formatted_output.append("<!-- Publication -->")
        formatted_output.append(set_publication_visibility(item, i >= 2))
    formatted_output.append("<!-- Publication end -->")

    new_index = splitted_html[0:pub_start - 1]
    new_index.extend(formatted_output)
    new_index.extend(splitted_html[pub_end:])

    updated_index = "\n".join(new_index)

    # print(updated_index)

    with open("__updated_index__.html", "w") as f:
       f.write(updated_index)
