*** Settings ***
Documentation     Smoke tests for 2GP Package Development
Library           Collections
Library           cumulusci.robotframework.PageObjects
Library           cumulusci.robotframework.Salesforce
Resource          robot/resources/common.resource

Suite Setup       Run keywords
...               Open Test Browser
...               Setup Test Data
Suite Teardown    Close All Browsers

*** Variables ***
${BROWSER}        chrome
${ACCOUNT_NAME}   Robot Test Account
${CONTACT_FNAME}  Robot
${CONTACT_LNAME}  Contact

*** Keywords ***
Setup Test Data
    [Documentation]    Create test data for smoke tests
    ${account_id}=    Salesforce Insert    Account
    ...    Name=${ACCOUNT_NAME}
    ...    Type=Customer - Direct
    ...    Industry=Technology
    Set Suite Variable    ${ACCOUNT_ID}    ${account_id}

*** Test Cases ***
Verify Package Installation
    [Documentation]    Verify that the package is properly installed
    [Tags]    smoke    installation
    
    # Check if custom objects are accessible
    Go To Lightning Setup
    Click Link    Object Manager
    Page Should Contain    Custom Objects
    
    # Verify our custom components are available
    Go To App Launcher
    Click Link    ${APP_NAME}
    Current Page Should Be    Home    ${APP_NAME}

Create Account Via UI
    [Documentation]    Test creating an account through the UI
    [Tags]    smoke    account    ui
    
    Go To Lightning Setup Home
    Click Object Button    Account    New
    
    # Fill out account form
    Populate Form
    ...    Account Name=${ACCOUNT_NAME} UI Test
    ...    Type=Customer - Direct
    ...    Industry=Technology
    
    Click Modal Button    Save
    
    # Verify account was created
    Current Page Should Be    Details    Account
    Page Should Contain    ${ACCOUNT_NAME} UI Test

Create Contact With Account Relationship
    [Documentation]    Test creating a contact with account relationship
    [Tags]    smoke    contact    relationship
    
    Go To Record Home    ${ACCOUNT_ID}
    
    # Navigate to related contacts
    Click Related List Button    Contacts    New
    
    # Fill contact form
    Populate Form
    ...    First Name=${CONTACT_FNAME}
    ...    Last Name=${CONTACT_LNAME}
    ...    Email=robot.contact@example.com
    
    Click Modal Button    Save
    
    # Verify contact creation and relationship
    Current Page Should Be    Details    Contact
    Page Should Contain    ${CONTACT_FNAME} ${CONTACT_LNAME}
    
    # Verify account relationship
    ${account_link}=    Get WebElement    xpath=//a[contains(@href,'${ACCOUNT_ID}')]
    Should Be True    ${account_link} is not None

Test Opportunity Creation Workflow
    [Documentation]    Test the complete opportunity creation workflow
    [Tags]    smoke    opportunity    workflow
    
    Go To Record Home    ${ACCOUNT_ID}
    
    # Create new opportunity
    Click Related List Button    Opportunities    New
    
    Populate Form
    ...    Opportunity Name=Robot Test Opportunity
    ...    Close Date=12/31/2024
    ...    Stage=Prospecting
    ...    Amount=50000
    
    Click Modal Button    Save
    
    # Verify opportunity creation
    Current Page Should Be    Details    Opportunity
    Page Should Contain    Robot Test Opportunity
    Page Should Contain    $50,000.00
    
    # Test stage progression
    Edit Current Record
    Select From Dropdown    Stage    Qualification
    Click Modal Button    Save
    
    # Verify stage update
    Page Should Contain    Qualification

Verify Data Validation Rules
    [Documentation]    Test that validation rules are working correctly
    [Tags]    smoke    validation
    
    Go To Object Home    Opportunity
    Click Object Button    Opportunity    New
    
    # Try to create opportunity with invalid data
    Populate Form
    ...    Opportunity Name=Invalid Opportunity
    ...    Close Date=01/01/2020    # Past date
    ...    Stage=Prospecting
    ...    Amount=-1000             # Negative amount
    
    Click Modal Button    Save
    
    # Should see validation errors
    Page Should Contain    Error
    Page Should Contain    amount must be greater than zero
    
    # Fix the errors
    Clear Field Value    Amount
    Type Text    Amount    10000
    
    Clear Field Value    Close Date
    Type Text    Close Date    12/31/2024
    
    Click Modal Button    Save
    
    # Should now save successfully
    Current Page Should Be    Details    Opportunity

Test Search Functionality
    [Documentation]    Test global search functionality
    [Tags]    smoke    search
    
    # Use global search
    Type Text    input[placeholder*="Search"]    ${ACCOUNT_NAME}
    Press Keys    input[placeholder*="Search"]    ENTER
    
    # Verify search results
    Wait Until Page Contains Element    lightning-formatted-rich-text
    Page Should Contain    ${ACCOUNT_NAME}
    
    # Click on search result
    Click Link    ${ACCOUNT_NAME}
    Current Page Should Be    Details    Account

Test Lightning App Navigation
    [Documentation]    Test navigation between different Lightning apps
    [Tags]    smoke    navigation
    
    # Switch to Sales app
    Go To App    Sales
    Current Page Should Be    Home    Sales
    
    # Verify navigation items
    Page Should Contain Element    lightning-navigation
    Click Link    Accounts
    Current Page Should Be    Listing    Account
    
    # Switch to Service app
    Go To App    Service
    Current Page Should Be    Home    Service
    Click Link    Cases
    Current Page Should Be    Listing    Case

Verify Reports And Dashboards
    [Documentation]    Test that reports and dashboards are accessible
    [Tags]    smoke    reports
    
    Go To App    Analytics
    
    # Check reports
    Click Link    Reports
    Current Page Should Be    Listing    Report
    
    # Check dashboards  
    Click Link    Dashboards
    Current Page Should Be    Listing    Dashboard
    
    # Verify we can access standard reports
    Click Link    All Reports
    Page Should Contain    Standard Reports

Test Mobile Responsiveness
    [Documentation]    Test mobile view functionality
    [Tags]    smoke    mobile
    
    # Switch to mobile view
    Set Viewport Size    375    667  # iPhone dimensions
    
    Go To Record Home    ${ACCOUNT_ID}
    
    # Verify mobile elements are present
    Page Should Contain Element    slds-context-bar
    Page Should Contain Element    forceActionsText
    
    # Test mobile actions
    Click Element    forceActionsText
    Page Should Contain    Edit
    Page Should Contain    Delete
    
    # Reset to desktop view
    Set Viewport Size    1280    1024

Performance Test - Page Load Times
    [Documentation]    Basic performance test for page load times
    [Tags]    smoke    performance
    
    ${start_time}=    Get Time    epoch
    Go To Record Home    ${ACCOUNT_ID}
    ${end_time}=    Get Time    epoch
    
    ${load_time}=    Evaluate    ${end_time} - ${start_time}
    Should Be True    ${load_time} < 5    Page load took too long: ${load_time} seconds
    
    Log    Account page loaded in ${load_time} seconds

*** Keywords ***
Go To App
    [Arguments]    ${app_name}
    [Documentation]    Navigate to specified Lightning app
    Open App Launcher
    Click Link    ${app_name}

Go To Lightning Setup
    [Documentation]    Navigate to Lightning Setup
    Click Element    button[title="Setup"]
    Click Link    Setup

Open App Launcher
    [Documentation]    Open the Lightning App Launcher
    Click Element    button[title="App Launcher"]
    Wait Until Page Contains Element    lightning-app-launcher
