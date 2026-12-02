import os
import subprocess
import logging
import datetime
# import time
import sys
from pathlib import Path
import re
import shutil
import traceback

import commoncsv
from commonlogging import main
import commondatetime
import commonhash
import commonfilesystem


def appendGlobalException(customer, message, data):

    exceptionInstance = {}
    exceptionInstance.clear()
    exceptionInstance['message'] = message
    exceptionInstance['data'] = data
    exceptionInstance['customer'] = customer
    globalExceptions.append(exceptionInstance)


localDev = True

# Clear the screen
subprocess.run("cls" if os.name == "nt" else "clear", shell=(os.name == "nt"))

# Setup logging
scriptname = os.path.basename(__file__)
loglevel = "CRITICAL"

# Call main function
if (__name__ == "__main__"):
    main(scriptname, loglevel, localDev)

logging.critical(scriptname)
currenttime = str(datetime.datetime.now(datetime.timezone.utc))
logging.critical('Start: ' + currenttime)

pathBase = Path.home() / "source" / "data"

pathLogs = pathBase / "logs"
commonfilesystem.delete_and_create_folder(pathLogs)

dataRoot = commoncsv.loadCscvIntoList(pathBase / "root.csv")

globalExceptions = []
globalExceptions.clear()

for dataItem in dataRoot:

    customer = dataItem['customer']
    customeruuid = dataItem['uuid']
    logging.critical("Customer: " + customer)
    logging.critical("Customer UUID: " + customeruuid)

    # Inputs
    customerPath = pathBase / customeruuid
    metadataPath = customerPath / "metadata"
    mappingPath = customerPath / "mapping"
    inputPath = customerPath / "input"

    # Outputs
    outputPath = customerPath / "output"
    commonfilesystem.delete_and_create_folder(outputPath)

    files = []
    files.clear()

    with os.scandir(inputPath) as entries:
        files = [e.path for e in entries if e.is_file() and e.name != ".DS_Store"]

    files.sort()

    for file in files:
        logging.info(file)

    outputLedger = []
    outputLedger.clear()

    outputLedgerData = []
    outputLedgerData.clear()

    fileCorrection = []
    fileCorrection.clear()
    fileCorrection = commoncsv.loadCscvIntoList(str(metadataPath) + "/" + 'fileCorrection.csv')
    fileCorrectionById = {row["hash"]: row for row in fileCorrection}

    regexMaps = []
    regexMaps.clear()
    try:
        regexMaps = commoncsv.loadCscvIntoList(metadataPath / 'regex-map.csv')
    except Exception as e:
        logging.critical('Exception handled. Stack trace is as follows:')
        logging.critical(traceback.print_exc())
        appendGlobalException(customer, "Error loading regexMap.csv.", traceback.print_exc())

    transactionMaps = []
    transactionMaps.clear()
    try:
        transactionMaps = commoncsv.loadCscvIntoList(metadataPath / 'transaction-map.csv')
    except Exception as e:
            logging.critical('Exception handled. Stack trace is as follows:')
            logging.critical(traceback.print_exc())
            appendGlobalException(customer, "Error loading transaction-map.csv.", traceback.print_exc())

    transactionIds = []
    transactionIds.clear()

    transactionIdDupes = []
    transactionIdDupes.clear()

    logging.critical("CSV File Correction")

    for file in files:

        if file == ".DS_Store":
            continue
        inputData = commoncsv.loadCscvIntoList(file)
        logging.info(file)
        hashOfKeys = commonhash.hashDictKeys(inputData[0])
        logging.info(hashOfKeys)
        matchFileCorrection = fileCorrectionById.get(hashOfKeys)
        if matchFileCorrection is None:
            continue
        else:
            matchRowsToRemove = int(matchFileCorrection['rowsToRemove'])
            commoncsv.remove_first_n_rows(file, matchRowsToRemove)

    logging.critical("CSV Data Mapping")

    for file in files:

        if file == ".DS_Store":
            continue
        logging.info(file)
        inputData = commoncsv.loadCscvIntoList(file)
        hashOfKeys = commonhash.hashDictKeys(inputData[0])
        logging.info(hashOfKeys)

        mapping = {}
        mapping.clear()
        mapping = commoncsv.loadCscvIntoList(str(mappingPath) + "/" + hashOfKeys + ".csv")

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
                            dataRow[mappingRow['outputField']] = value
                        elif value == "":
                            if mappingRow['NullHandling'] == "SetToZero":
                                value = float(0)
                                dataRow[mappingRow['outputField']] = value

            autogeneratedTransactionId = commonhash.hashDictValues(inputDataRow)
            dataRow['autogeneratedTransactionId'] = autogeneratedTransactionId

            dataRow['dataFile'] = file

            logging.info(autogeneratedTransactionId)

            if autogeneratedTransactionId not in transactionIds:
                transactionIds.append(autogeneratedTransactionId)
            else:
                logging.info('Checking - Created reference for Transaction ID is a duplicate: ' + autogeneratedTransactionId)
                item = {}
                item.clear
                item['autogeneratedTransactionId'] = autogeneratedTransactionId
                # item['rowdata'] = str(inputDataRow)
                transactionIdDupes.append(item)

            outputLedgerData.append(dataRow)

    dupeAnalysis = []
    dupeAnalysis.clear()

    if len(transactionIdDupes) > 0:
        for dupe in transactionIdDupes:
            for outputLedgerDataRow in outputLedgerData:
                if outputLedgerDataRow['autogeneratedTransactionId'] == dupe['autogeneratedTransactionId']:
                    dupeAnalysis.append(outputLedgerDataRow)
        dupeAnalysisFields = dupeAnalysis[0].keys()
        commoncsv.writeArrayToCsv(dupeAnalysisFields, dupeAnalysis, str(outputPath) + "/transactionIdDupeAnalysis.csv")

    
    logging.critical("Description List")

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

    descriptionsList = sorted(descriptionsList, key=lambda x: (x['Description']))

    descriptionsListFields = descriptionsList[0].keys()
    commoncsv.writeArrayToCsv(descriptionsListFields, descriptionsList, str(outputPath) + "/descriptionsList.csv")

    logging.critical("Tax Mapping")

    taxRates = []
    taxRates.clear()
    taxRates = commoncsv.loadCscvIntoList(str(metadataPath) + "/" + 'state_sales_tax_rates.csv')
    taxRatesById = {row["State"]: row for row in taxRates}

    taxInformations = []
    taxInformations.clear()
    taxInformations = commoncsv.loadCscvIntoList(str(metadataPath) + "/" + 'taxInformation.csv')
    taxInformationsById = {row["Description"]: row for row in taxInformations}

    for outputLedgerDataRow in outputLedgerData:

        outputLedgerDataRow['State'] = None
        outputLedgerDataRow['TaxRate'] = 0
        outputLedgerDataRow['Expense Category Tax'] = 0

        matchTaxInformation = taxInformationsById.get(outputLedgerDataRow['Description'])

        if matchTaxInformation is None:
            continue
        matchTaxRate = taxRatesById.get(matchTaxInformation['state'])

        outputLedgerDataRow['State'] = matchTaxRate['State']
        outputLedgerDataRow['TaxRate'] = matchTaxRate['StateAndLocalRate']
        if isinstance(outputLedgerDataRow['Amount'], str):
            outputLedgerDataRow['Amount'] = outputLedgerDataRow['Amount'].replace(",","")
        cleanAmount = float(outputLedgerDataRow['Amount'])

        outputLedgerDataRow['Expense Category Tax'] = cleanAmount - (cleanAmount / (1 + float(outputLedgerDataRow['TaxRate'])))

    logging.critical("Category Mapping")

    for outputLedgerDataRow in outputLedgerData:
        foundRegexMatch = False
        matchCategoryTypeResult = ''
        matchCategoryResult = ''
        matchCategoryTaxResult = ''
        for regexMap in regexMaps:
            currentPattern = rf"{regexMap['pattern']}"
            if regexMap['group'] != '':
                currentGroup = int(regexMap['group'])
            else:
                currentGroup = 0
            currentGroupResult = regexMap['groupresult']
            currentUuid = regexMap['uuid']
            matchPattern = re.match(currentPattern, outputLedgerDataRow['Description'])
            if matchPattern:
                # logging.critical(currentGroup)
                # logging.critical(currentUuid)
                if currentGroup != 0:
                    matchGroup = matchPattern.group(currentGroup)
                    if matchGroup == currentGroupResult:
                        matchCategoryTypeResult = regexMap['categorytype']
                        matchCategoryResult = regexMap['category']
                        matchCategoryTaxResult = regexMap['taxcategory']
                        foundRegexMatch = True
                else:
                    # logging.critical(regexMap['categorytype'])
                    matchCategoryTypeResult = regexMap['categorytype']
                    matchCategoryResult = regexMap['category']
                    matchCategoryTaxResult = regexMap['taxcategory']
                    foundRegexMatch = True
        outputLedgerDataRow['Expense Category Type'] = matchCategoryTypeResult
        outputLedgerDataRow['Expense Category'] = matchCategoryResult
        outputLedgerDataRow['Expense Category Tax'] = matchCategoryTaxResult

        if outputLedgerDataRow['Expense Category Type'] == '' or outputLedgerDataRow['Expense Category'] == '':
            for transactionMap in transactionMaps:
                if transactionMap['Transaction ID'] == outputLedgerDataRow['Transaction ID']:
                    outputLedgerDataRow['Expense Category Type'] = transactionMap['categorytype']
                    outputLedgerDataRow['Expense Category'] = transactionMap['category']
                    outputLedgerDataRow['Expense Category Tax'] = transactionMap['taxcategory']
                    break

    outputLedgerDataFields = outputLedgerData[0].keys()
    commoncsv.writeArrayToCsv(outputLedgerDataFields, outputLedgerData, str(outputPath) + "/outputLedgerData.csv")

if len(globalExceptions) > 0:
    globalExceptionsFields = globalExceptions[0].keys()
    commoncsv.writeArrayToCsv(globalExceptionsFields, globalExceptions, str(pathLogs) + "/globalExceptions.csv")
else:
    logging.critical('No global exceptions.')

currenttime = str(datetime.datetime.now(datetime.timezone.utc))
logging.critical('End: ' + currenttime)

sys.exit()