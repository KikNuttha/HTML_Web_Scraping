import requests
from bs4 import BeautifulSoup
import pandas as pd
import os
import time

class AspxScraper:
    def __init__(self, url, output_folder, target_file):
        self.url = url
        self.output_folder = output_folder
        self.target_file = target_file
        self.session = requests.Session()
        # Browser headers to bypass basic security blocks
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Referer': self.url
        })
        self.all_data = []

    def get_asp_params(self, soup):
        """Extracts required ASP.NET tokens safely."""
        params = {}
        fields = ['__VIEWSTATE', '__VIEWSTATEGENERATOR', '__EVENTVALIDATION', '__VIEWSTATEENCRYPTED', '__LASTFOCUS']
        for field in fields:
            element = soup.find('input', id=field)
            params[field] = element['value'] if element else ""
        return params

    def apply_filter_search(self, group_value):
        response = self.session.get(self.url)
        soup = BeautifulSoup(response.text, 'html.parser')
        asp_params = self.get_asp_params(soup)

        payload = {
            **asp_params,
            'ctl00$ContentPlaceHolder1$ddlDocGroup': group_value,
            'ctl00$ContentPlaceHolder1$btnSearch': 'Search'
        }
        
        res = self.session.post(self.url, data=payload)
        return BeautifulSoup(res.text, 'html.parser')

    def jump_to_page(self, page_number, soup):
        """Simulates selecting a page from the ddlPageSelector dropdown."""
        asp_params = self.get_asp_params(soup)
        
        # Target the dropdown ID found in your HTML snippet
        selector_id = 'ctl00$ContentPlaceHolder1$dgDocument$ctl33$ddlPageSelector'
        
        payload = {
            '__EVENTTARGET': selector_id,
            '__EVENTARGUMENT': '',
            '__LASTFOCUS': '',
            **asp_params,
            selector_id: str(page_number)
        }
        
        # We must use POST to submit the 'change' event to ASP.NET
        response = self.session.post(self.url, data=payload)
        return BeautifulSoup(response.text, 'html.parser')
    
    def parse_table(self, soup,group_name):
        """Extracts row data and handles both Thai and English links."""
        try:
            # Main data table is typically index 8
            table = soup.find_all('table')[8]
            rows = table.find_all('tr', class_=['nonebgnewsWhite', 'nonebgnewsGray'])
            
            for row in rows:
                cells = row.find_all('td')
                if len(cells) < 6: continue
                
                # Logic to handle TH and ENG links in the 6th column
                link_tags = cells[5].find_all('a')
                th_link = ""
                eng_link = ""
                
                for tag in link_tags:
                    text = tag.get_text(strip=True).upper()
                    href = tag.get('href', '')
                    if "TH" in text:
                        th_link = href
                    elif "ENG" in text:
                        eng_link = href
                    elif len(link_tags) == 1:
                        th_link = href # Fallback for single link rows

                self.all_data.append({
                    "Group_Filter": group_name,
                    "Type": cells[0].get_text(strip=True),
                    "Date": " ".join(cells[1].get_text().split()),
                    "Subject": cells[3].get_text(strip=True),
                    "Status": cells[4].find('img').get('title', '') if cells[4].find('img') else "",
                    "Link_TH": th_link,
                    "Link_ENG": eng_link
                })
        except Exception as e:
            print(f"Error parsing table content: {e}")


    def scrape(self, filter_dict, end_page=1):
        """ฟังก์ชันหลัก: วนลูปตามหมวดหมู่ และวนลูปตามจำนวนหน้า"""
        try:
            for group_name, group_value in filter_dict.items():
                print(f"\n--- เริ่มค้นหาหมวด: {group_name} (Value: {group_value}) ---")
                
                # 1. กดค้นหาหมวดหมู่
                soup = self.apply_filter_search(group_value)

                # 2. วนลูปเก็บข้อมูลตามจำนวนหน้า
                for current_page in range(1, end_page + 1):
                    print(f"   Scraping Page {current_page} of {end_page}...")
                    self.parse_table(soup, group_name)
                    print(f"   Collected {len(self.all_data)} total rows.")

                    if current_page < end_page:
                        time.sleep(1.5)
                        soup = self.jump_to_page(current_page + 1, soup)
            
            self.save_to_csv()

        except Exception as e:
            print(f"Scraping failed: {e}")

    def save_to_csv(self):
        """Saves data to CSV with Thai language support."""
        if not self.all_data:
            print("No data collected.")
            return

        if not os.path.exists(self.output_folder):
            os.makedirs(self.output_folder)
            
        df = pd.DataFrame(self.all_data)
        save_path = os.path.join(self.output_folder, self.target_file)
        # 'utf-8-sig' allows Excel to open Thai text correctly
        df.to_csv(save_path, index=False, encoding='utf-8-sig')
        print(f"Success! {len(df)} rows saved to {save_path}")

if __name__ == '__main__':
    url = 'https://app.bot.or.th/FIPCS/Thai/PFIPCS_list.aspx'
    output_folder = "./data"
    
    target_file = "filter_data.csv"
    
    # -- fillter as wanted --
    filters = {
        "สถาบันการเงิน": "1",
        # "ตลาดการเงิน": "2",
        # "ระบบการชำระเงิน": "3",
        # "การควบคุมการแลกเปลี่ยนเงิน": "4",
        # "กองทุนฟื้นฟู": "5"
    }
    
    scraper = AspxScraper(url, output_folder, target_file)
    # scraper.scrape(filters)
    
    # -- specify any range (e.g., 1 to 369) --
    scraper.scrape(filter_dict=filters, end_page=10)