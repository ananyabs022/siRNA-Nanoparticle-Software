import time
import re

import pandas as pd
import requests

from io import StringIO

from bs4 import BeautifulSoup

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions

import browser_selector
from jobs import JobStatus, Job
import sense

class Pipeline:

    def __init__(self, job: Job, sequence: str, nanoparticle: str):
        self.job = job
        self.job.status = JobStatus.RUNNING
        sequence = sequence.lower().replace('u', 't')
        self.sequence = sequence
        self.nanoparticle = nanoparticle
        self.job.nanoparticle = nanoparticle
        # options = Options()
        # options.add_argument("--headless=new")
        self.job.details = "Opening browser"
        # options.binary_location = '/usr/bin/brave'
        # driver = webdriver.Chrome(options=options)
        driver = browser_selector.get_browser_driver()
        print(driver)
        print("Browser opened")
        self.driver = driver
        self.job.progress = 5


    def siDirect_basic_setup(self):

        self.driver.get("https://sidirect2.rnai.jp/")
        siDirect_textarea = self.driver.find_element(By.ID, 'useq')
        siDirect_textarea.clear()
        siDirect_textarea.send_keys(self.sequence)

        siDirect_more_options = self.driver.find_element(By.ID, 'more1')
        siDirect_more_options.click()

        UorRorA_checkbox = self.driver.find_element(By.NAME, 'UorRorA')
        UorRorA_checkbox.click()


    def siDirect_less_specific(self):
        siDirect_hide_less_specific = self.driver.find_element(By.ID, 'hideLessSpecific')
        siDirect_hide_less_specific.click()


    def siDirect_temp_30(self):
        siDirect_seedTmMax = self.driver.find_element(By.NAME, 'seedTmMax')
        siDirect_seedTmMax.send_keys("\b\b\b\b30")


    def siDirect_submit(self):
        siDirect_design_siRNA_button = self.driver.find_element(By.CSS_SELECTOR, "input[value='design siRNA']")
        siDirect_design_siRNA_button.click()


    def siDirect_get_output(self):
        siDirect_output_screen_reached = expected_conditions.presence_of_element_located(
            (By.CSS_SELECTOR, 'textarea:read-only'))
        WebDriverWait(self.driver, 300).until(siDirect_output_screen_reached)
        siDirect_output_table = None
        try:
            siDirect_output_table = self.driver.find_element(By.CSS_SELECTOR, 'table[cellspacing="0"][cellpadding="2"]')
        except:
            return None

        siDirect_output_table_HTML = siDirect_output_table.get_attribute('outerHTML')
        siDirect_output = pd.read_html(StringIO(siDirect_output_table_HTML))[0].iloc[3:, [0, 1, 2, 3]]
        if (siDirect_output.shape[0] < 15):
            return None
        siDirect_output.columns = ['POSITION', 'SEQUENCE', 'GUIDE PASSENGER', 'RULES']
        siDirect_output[['GUIDE', 'PASSENGER']] = siDirect_output['GUIDE PASSENGER'].str.split(' ', expand=True)
        siDirect_output = siDirect_output.drop(columns='GUIDE PASSENGER')
        return siDirect_output

    def query_siDirect(self):
        self.job.details = "Querying siDirect"

        siDirect_final_output = None

        for i in range(0, 3):
            self.siDirect_basic_setup()
            if i > 0:
                self.siDirect_less_specific()
            if i > 1:
                self.siDirect_temp_30()
            self.siDirect_submit()
            siDirect_final_output = self.siDirect_get_output()
            if siDirect_final_output is not None:
                break

        return siDirect_final_output

    def simplify_range(self, s):
        parts = s.split()
        first = parts[0]
        start, end = first.split('-------')
        start = int (start) - 2
        return f"{start}-{end}"

    def query_siRNApred(self):

        self.job.details = "Querying siRNApred"
        self.driver.get('https://webs.iiitd.edu.in/raghava/sirnapred/submit1.html')

        siRNApred_textarea = self.driver.find_element(By.ID, 'seq')
        siRNApred_textarea.send_keys(self.sequence)

        siRNApred_submit_button = self.driver.find_element(By.CSS_SELECTOR, "input[type='Submit']")
        button_html = siRNApred_submit_button.get_attribute('outerHTML')
        siRNApred_submit_button.click()

        siRNApred_output_table_present = expected_conditions.presence_of_element_located(
            (By.CSS_SELECTOR, 'table[cellspacing="2"][width="80%"][align="center"][bgcolor="#ffffff"]'))
        WebDriverWait(self.driver, 300).until(siRNApred_output_table_present)

        siRNApred_output_table = self.driver.find_element(By.CSS_SELECTOR,
                                                     'table[cellspacing="2"][width="80%"][align="center"][bgcolor="#ffffff"]')
        siRNApred_output_table_HTML = siRNApred_output_table.get_attribute('outerHTML')
        siRNApred_output = pd.read_html(StringIO(siRNApred_output_table_HTML))[0]

        siRNApred_final_output = siRNApred_output.iloc[1:, [0, 1, 2]]
        siRNApred_final_output.columns = ['SEQUENCE', 'POSITION', 'SCORE']

        siRNApred_final_output['POSITION'] = siRNApred_final_output['POSITION'].apply(self.simplify_range)

        siRNApred_final_output[['PASSENGER', 'GUIDE']] = siRNApred_final_output['SEQUENCE'].apply(
            lambda s: pd.Series([seq.upper() for seq in re.findall(r'[acgu]+', s.lower())[:2]])
        )
        siRNApred_final_output['GUIDE'] = siRNApred_final_output['GUIDE'].apply(lambda s: s[::-1])
        siRNApred_final_output = siRNApred_final_output.drop(columns='SEQUENCE')

        return siRNApred_final_output

    def pool_results(self, siDirect_final_output, siRNApred_final_output):

        self.job.details = "Pooling top results"
        top_results = pd.merge(siDirect_final_output, siRNApred_final_output, on=['POSITION', 'GUIDE', 'PASSENGER']
                               ).sort_values(by='SCORE', ascending=False
                                             ).sort_values(
            by='RULES',
            key=lambda x: pd.Series(list(zip(
                x.str.contains('U'),
                x.str.len()
            ))),
            ascending=False, kind='mergesort'
        ).head(15
               ).reset_index(drop=True)

        return top_results

    def query_DuplexFold(self, siRNA_list: pd.DataFrame) -> pd.DataFrame:
        rows_failed = []
        siRNA_list_length = siRNA_list.shape[0]
        starting_progress = self.job.progress
        remaining_progress = 90 - starting_progress

        for row in siRNA_list.itertuples(index=True):

            self.job.details = f"Querying DuplexFold ({row.Index + 1}/{siRNA_list_length})"
            self.job.progress = starting_progress + (row.Index + 1) / siRNA_list_length * remaining_progress

            self.driver.get('https://rna.urmc.rochester.edu/RNAstructureWeb/Servers/DuplexFold/DuplexFold.html')

            DuplexFold_textarea1 = self.driver.find_element(By.NAME, 'seqBox')
            DuplexFold_textarea2 = self.driver.find_element(By.NAME, 'seqBox2')
            DuplexFold_submit_button = self.driver.find_element(By.CSS_SELECTOR, 'input[type="submit"]')

            DuplexFold_textarea1.send_keys(row.PASSENGER)
            DuplexFold_textarea2.send_keys(row.GUIDE)
            DuplexFold_submit_button.click()

            DuplexFold_downloads_present = expected_conditions.presence_of_element_located(
                (By.CSS_SELECTOR, '#downloads'))
            WebDriverWait(self.driver, 60).until(DuplexFold_downloads_present)

            DuplexFold_downloads = self.driver.find_element(By.CSS_SELECTOR, '#downloads')

            soup = BeautifulSoup(DuplexFold_downloads.get_attribute('innerHTML'), 'html.parser')
            ct_file_link_href = soup.find_all('a')[-1]['href'][6:]
            ct_file_url = f"https://rna.urmc.rochester.edu/RNAstructureWeb/Servers/DuplexFold/{ct_file_link_href}"

            response = requests.get(ct_file_url)
            response_remaining_lines = '\n'.join(response.text.splitlines()[1:])
            final_ct_response = '\nIndex Nucleotide Prev Next Pair Copy\n' + response_remaining_lines
            ct_file = pd.read_csv(StringIO(final_ct_response), sep=r'\s+')

            ideal_unpaired = [20, 21, 22, 23, 24, 44, 45]
            unpaired_nts = (ct_file['Pair'] == 0)
            unpaired_positions = ct_file.loc[unpaired_nts, 'Index'].tolist()

            if set(unpaired_positions) != set(ideal_unpaired):
                rows_failed.append(row.Index)
            time.sleep(1)

        DuplexFold_passed = siRNA_list.drop(index=rows_failed).reset_index(drop=True)
        return DuplexFold_passed

    def run(self):
        print(self.nanoparticle)
        siDirect_outputs = self.query_siDirect()
        self.job.progress = 10

        siRNApred_outputs = self.query_siRNApred()
        self.job.progress = 20

        pooled_siRNAs = self.pool_results(siDirect_outputs, siRNApred_outputs)
        self.job.progress = 25

        DuplexFold_outputs = self.query_DuplexFold(pooled_siRNAs)
        self.job.output = DuplexFold_outputs
        self.job.json_output = DuplexFold_outputs.to_json

        if self.nanoparticle != "None":
            print(self.nanoparticle)
            self.job.details = "Predicting monomer docking score"
            predicted_docking_score = sense.run_prediction_model(DuplexFold_outputs['GUIDE'], self.nanoparticle)
            DuplexFold_outputs['PREDICTED DOCKING SCORE'] = predicted_docking_score
            self.job.progress = 95

        self.job.progress = 100
        self.job.details = "Job Complete!"
        self.job.status = JobStatus.COMPLETE
