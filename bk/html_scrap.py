from bs4 import BeautifulSoup
import requests
import pandas as pd
import os

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

class Get_HTML:
    def __init__(self, url, file_path):
        self.url = url
        self.file_path = file_path

    def fetch_html(self):
        try:
            response = requests.get(self.url)
            response.encoding = 'utf-8'
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser', from_encoding='utf-8')
                print("HTML content successfully retrieved and parsed.") 
                table = soup.find_all('table')[8]
                column_data = table.find_all('tr', class_=['nonebgnewsWhite','nonebgnewsGray']) 
                all_rows = []

                for row in column_data:
                    cells = row.find_all('td')

                    if len(cells) < 6:
                        continue
                    
                    # 1. ประเภทเอกสาร
                    doc_type = cells[0].get_text(strip=True)
                    
                    # 2. วันที่
                    date = " ".join(cells[1].get_text().split())
                    
                    # 3. เรื่อง
                    subject_p = cells[3].find('p', class_='setrow')
                    subject = subject_p.get_text(strip=True) if subject_p else cells[3].get_text(strip=True)
                    
                    # 4. สถานะ
                    status_img = cells[4].find('img')
                    status = status_img.get('title', '') if status_img else ""
                    
                    # 5. Link
                    link_tag = cells[5].find('a')
                    pdf_url = link_tag.get('href') if link_tag else ""

                    # Store row as a dictionary
                    all_rows.append({
                        "Type": doc_type,
                        "Date": date,
                        "Subject": subject,
                        "Status": status,
                        "Link": pdf_url
                    })

                df = pd.DataFrame(all_rows)
                df.to_csv(os.path.join(self.file_path, "html_data.csv"), index=False, encoding='utf-8-sig')
                return soup

            else:
                raise Exception(f"Failed to retrieve HTML content. Status code: {response.status_code}")
                return None
        except Exception as e:
            print(f"An error occurred: {e}")
            return None
        
    # def get_next_page(soup):
    #     page = soup.find('div', class_='paginnews')
    #     if not page.find('div', class_='t-last col-md-1 col-sm-2')
    #         url = 'https://app.bot.or.th/FIPCS/Thai/PFIPCS_list.aspx' + str(page.find('a')['href'])
    #     return url
    
    def get_total_pages(self):
        # Find the span with the total number (369)
        soup = self.fetch_html()
        total_span = soup.find('span', id='ctl00_ContentPlaceHolder1_dgDocument_ctl33_pagetotal')
        if total_span:
            return int(total_span.get_text(strip=True))
        return 1

    def has_next_page(self):
        # Check if the 'NEXT' link exists
        soup = self.fetch_html()
        next_btn = soup.find('a', id='ctl00_ContentPlaceHolder1_dgDocument_ctl33_btnNext')
        return next_btn is not None
    
if __name__ == '__main__':
    url = 'https://app.bot.or.th/FIPCS/Thai/PFIPCS_list.aspx'
    file_path = "./data"
    
    html_scraper = Get_HTML(url,file_path)
    total_pages = html_scraper.get_total_pages()
    has_next = html_scraper.has_next_page()
    
    print(f"Total Pages: {total_pages}")
    print(f"Has Next Page: {has_next}")
    
    result_df = html_scraper.fetch_html()