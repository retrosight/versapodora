import os
import logging
import datetime
import time
import sys
from pathlib import Path
import re

import commoncsv
import commonlogging
from commonlogging import main
import commondatetime


localDev = True

# Clear the screen
os.system('cls' if os.name == 'nt' else 'clear')

# Setup logging
scriptname = os.path.basename(__file__)
loglevel = "CRITICAL"

# Call main function
if (__name__ == "__main__"):
    main(scriptname, loglevel, localDev)

logging.critical(scriptname)
currenttime = str(datetime.datetime.now(datetime.timezone.utc))
logging.critical('Start: ' + currenttime)

pathBase = Path.home() / "Documents" / "Finances" / "Spending Analysis" / "2026"
inputPath = pathBase / "input"
outputPath = pathBase / "output"
metadataPath = pathBase / "metadata"
mappingPath = pathBase / "mapping"

files = []
files.clear()

for filename in os.listdir(inputPath):
    files.append(filename)

files.sort()

outputLedger = []
outputLedger.clear()

outputLedgerData = []
outputLedgerData.clear()

fileCorrection = []
fileCorrection.clear()
fileCorrection = commoncsv.loadCscvIntoList(str(metadataPath) + "/" + 'fileCorrection.csv')
fileCorrectionById = {row["hash"]: row for row in fileCorrection}

logging.critical("CSV File Correction -----")

for file in files:

    if file == ".DS_Store":
        continue
    logging.critical(file)
    inputFilePath = str(inputPath) + "/" + file
    inputData = commoncsv.loadCscvIntoList(inputFilePath)
    hashOfKeys = commoncsv.hashDictKeys(inputData[0])
    logging.critical(hashOfKeys)
    matchFileCorrection = fileCorrectionById.get(hashOfKeys)
    if matchFileCorrection is None:
        continue
    else:
        matchRowsToRemove = int(matchFileCorrection['rowsToRemove'])
        commoncsv.remove_first_n_rows(inputFilePath, matchRowsToRemove)

logging.critical("CSV Data Mapping -----")

for file in files:

    if file == ".DS_Store":
        continue
    logging.critical(file)
    inputData = commoncsv.loadCscvIntoList(str(inputPath) + "/" + file)
    hashOfKeys = commoncsv.hashDictKeys(inputData[0])
    logging.critical(hashOfKeys)

    mapping = {}
    mapping.clear()
    mapping = commoncsv.loadCscvIntoList(str(mappingPath) + "/" + hashOfKeys + ".csv")
    # logging.critical(str(mappingPath) + "/" + hashOfKeys + ".csv")

    dataRowTemplate = {}
    dataRowTemplate.clear()

    for mappingRow in mapping:
        dataRowTemplate[mappingRow['outputField']] = ""

    for inputDataRow in inputData:

        dataRow = dataRowTemplate.copy()

        for (key, value) in inputDataRow.items():
            for mappingRow in mapping:
                if mappingRow['inputField'] == key:
                    if value != "":
                        if mappingRow['dateFormat'] != "":
                            value = commondatetime.convertDateToIso8601WithHint(value, mappingRow['dateFormat'])
                        if mappingRow['ReverseAmount'] == "True":
                            value = value.replace(",","")
                            value = float(value) * -1
                    elif value == "":
                        if mappingRow['NullHandling'] == "SetToZero":
                            value = float(0)
                    dataRow[mappingRow['outputField']] = value
        dataRow['dataFile'] = file
        outputLedgerData.append(dataRow)

logging.critical("Description List -----")

descriptionDupes = []
descriptionDupes.clear()

descriptionsList = []
descriptionsList.clear()

for outputLedgerDataRow in outputLedgerData:

    if outputLedgerDataRow['Description'] not in descriptionDupes:
        descriptionItem = {}
        descriptionItem.clear()
        descriptionItem['Description'] = outputLedgerDataRow['Description']
        descriptionsList.append(descriptionItem)
        descriptionDupes.append(outputLedgerDataRow['Description'])

descriptionsListFields = descriptionsList[0].keys()
commoncsv.writeArrayToCsv(descriptionsListFields, descriptionsList, str(outputPath) + "/descriptionsList.csv")

logging.critical("Tax Mapping -----")

taxRates = []
taxRates.clear()
taxRates = commoncsv.loadCscvIntoList(str(metadataPath) + "/" + 'state_sales_tax_rates.csv')
taxRatesById = {row["State"]: row for row in taxRates}

taxInformations = []
taxInformations.clear()
taxInformations = commoncsv.loadCscvIntoList(str(metadataPath) + "/" + 'taxInformation.csv')
taxInformationsById = {row["Description"]: row for row in taxInformations}

for outputLedgerDataRow in outputLedgerData:

    matchTaxInformation = taxInformationsById.get(outputLedgerDataRow['Description'])

    # if matchTaxInformation is None:
    #     logging.critical(outputLedgerDataRow['Description'])
    #     continue
    matchTaxRate = taxRatesById.get(matchTaxInformation['state'])

    outputLedgerDataRow['State'] = matchTaxRate['State']
    outputLedgerDataRow['TaxRate'] = matchTaxRate['StateAndLocalRate']
    if isinstance(outputLedgerDataRow['Amount'], str):
        outputLedgerDataRow['Amount'] = outputLedgerDataRow['Amount'].replace(",","")
    cleanAmount = float(outputLedgerDataRow['Amount'])

    outputLedgerDataRow['CalculatedTax'] = cleanAmount - (cleanAmount / (1 + float(outputLedgerDataRow['TaxRate'])))

outputLedgerDataFields = outputLedgerData[0].keys()
commoncsv.writeArrayToCsv(outputLedgerDataFields, outputLedgerData, str(outputPath) + "/outputLedgerData.csv")

sys.exit()