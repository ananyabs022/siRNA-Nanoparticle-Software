# Team MIT-MAHE Software Tool

## Description

Since siRNA is typically delivered using carriers to prevent degradation, nanoparticles are among the most commonly used delivery systems. The interaction between the nanoparticle and siRNA is a crucial factor in determining the most suitable siRNA based on binding stability. This software is a two-module automation tool designed to generate the optimal siRNA sequences for silencing target genes in various applications such as therapeutics and biotechnology. One module automates siRNA design, and another predicts the interaction between siRNA and nanoparticle.

To minimize computational requirements, the model we developed mimics the docking process—which measures molecular interactions—without performing actual docking simulations. It predicts a docking-like score that aids in selecting the most stable and compatible siRNA for a given nanoparticle. The siRNA design process is fully automated using Selenium, and an integrated machine learning model is employed to predict interaction stability between siRNA and nanoparticles.


## Installation

To work locally install this project, follow the steps below:

```bash
git clone https://gitlab.igem.org/2025/software-tools/mit-mahe.git
cd mit-mahe
python -m venv venv
. venv/bin/activate # on Linux, MacOS; or
. venv\Scripts\activate # on Windows
pip install -r requirements.txt
```

## Usage

To start the project, enter the following command into a terminal/powershell window:

```bash
uvicorn backend:app
```

Now, open a browser window and visit the following URL: [https://localhost:8000](https://localhost:8000)

Now, use the software using the following steps:

1. Enter the target gene sequence in the rectangular input box. It can be either the target mRNA sequence or gene sequence. It can either be just the sequence as a string, or following the FASTA format.
2. Select a nanoparticle from the dropdown list, or choose “None” if you only wish to design an siRNA sequence.
3. Click on the “Design siRNA” button.
4. After submission, you will see two options:
    - Check Status
    - Submit Another Job
5. A status page with a progress bar will appear, showing the status of the current job.
6. On completion of the job, a "View Output" button will appear.
7. On clicking it, the output of the software will be displayed, containing:
    - A table containing the list of siRNAs shortlisted by the software, containing the columns:
        - Sl. no.
        - POSITION
        - SEQUENCE
        - RULES
        - GUIDE
        - PASSENGER
        - SCORE
        - PREDICTED DOCKING SCORE (If a nanoparticle is chosen)
    - A button called "Download Output as CSV" for easy export of the output
    - A button called "Submit Another Job"
    
## Files

### backend.py

The FastAPI backend which runs the pipeline and serves the frontend pages.

### browser_selector.py

Selects a browser from the user's computer, to run the Selenium driver from.

### siUltimate.py

Contains the siRNA design pipeline code.

### sense.py

The file which runs the docking score prediction using the trained XGBoost model.

### xgboost_model.json

Contains the trained XGBoost model, used to predict the docking scores.

## Contributing

We are looking to collect more data for our model. If you are working in a lab which works with siRNA-nanoparticle nanoformulations, send us data at [softwareigemmitmahe@gmail.com](mailto:softwareigemmitmahe@gmail.com).

