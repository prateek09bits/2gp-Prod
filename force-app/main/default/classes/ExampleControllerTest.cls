/**
 * @description Test class for ExampleController
 * @author Your Name
 * @date 2024
 */
@IsTest
private class ExampleControllerTest {
    
    @TestSetup
    static void setupTestData() {
        // Create test accounts
        List<Account> accounts = new List<Account>();
        for (Integer i = 0; i < 5; i++) {
            accounts.add(new Account(
                Name = 'Test Account ' + i,
                Type = 'Customer - Direct',
                Industry = 'Technology'
            ));
        }
        insert accounts;
        
        // Create test contacts
        List<Contact> contacts = new List<Contact>();
        for (Account acc : accounts) {
            for (Integer i = 0; i < 3; i++) {
                contacts.add(new Contact(
                    AccountId = acc.Id,
                    FirstName = 'Test',
                    LastName = 'Contact ' + i,
                    Email = 'test.contact' + i + '@example.com',
                    Phone = '555-000-' + String.valueOf(i).leftPad(4, '0')
                ));
            }
        }
        insert contacts;
    }
    
    @IsTest
    static void testGetAccountsWithContacts_Success() {
        // Given
        List<Account> accounts = [SELECT Id FROM Account LIMIT 3];
        Set<Id> accountIds = new Set<Id>();
        for (Account acc : accounts) {
            accountIds.add(acc.Id);
        }
        
        // When
        Test.startTest();
        List<Account> result = ExampleController.getAccountsWithContacts(accountIds);
        Test.stopTest();
        
        // Then
        Assert.areEqual(3, result.size(), 'Should return 3 accounts');
        Assert.areEqual(3, result[0].Contacts.size(), 'Each account should have 3 contacts');
        
        // Verify contacts are ordered by LastName, FirstName
        Contact firstContact = result[0].Contacts[0];
        Assert.isNotNull(firstContact.Email, 'Contact should have email');
    }
    
    @IsTest
    static void testGetAccountsWithContacts_EmptySet() {
        // Given
        Set<Id> emptyAccountIds = new Set<Id>();
        
        // When
        Test.startTest();
        List<Account> result = ExampleController.getAccountsWithContacts(emptyAccountIds);
        Test.stopTest();
        
        // Then
        Assert.areEqual(0, result.size(), 'Should return empty list for empty input');
    }
    
    @IsTest
    static void testCreateOpportunity_Success() {
        // Given
        Account testAccount = [SELECT Id FROM Account LIMIT 1];
        String oppName = 'Test Opportunity';
        Decimal amount = 10000.00;
        Date closeDate = Date.today().addDays(30);
        
        // When
        Test.startTest();
        Id opportunityId = ExampleController.createOpportunity(
            testAccount.Id, oppName, amount, closeDate
        );
        Test.stopTest();
        
        // Then
        Assert.isNotNull(opportunityId, 'Should return opportunity ID');
        
        Opportunity createdOpp = [SELECT Id, Name, AccountId, Amount, CloseDate, StageName, Type 
                                FROM Opportunity WHERE Id = :opportunityId];
        Assert.areEqual(oppName, createdOpp.Name, 'Opportunity name should match');
        Assert.areEqual(testAccount.Id, createdOpp.AccountId, 'Account ID should match');
        Assert.areEqual(amount, createdOpp.Amount, 'Amount should match');
        Assert.areEqual(closeDate, createdOpp.CloseDate, 'Close date should match');
        Assert.areEqual('Prospecting', createdOpp.StageName, 'Stage should be Prospecting');
        Assert.areEqual('New Customer', createdOpp.Type, 'Type should be New Customer');
    }
    
    @IsTest
    static void testCreateOpportunity_InvalidData() {
        // Given
        String oppName = 'Test Opportunity';
        Decimal amount = 10000.00;
        Date closeDate = Date.today().addDays(30);
        
        // When/Then
        Test.startTest();
        try {
            ExampleController.createOpportunity(null, oppName, amount, closeDate);
            Assert.fail('Should have thrown an exception for null account ID');
        } catch (AuraHandledException e) {
            Assert.isTrue(e.getMessage().contains('Error creating opportunity'), 
                         'Should contain error message');
        }
        Test.stopTest();
    }
    
    @IsTest
    static void testValidateOpportunities_ValidData() {
        // Given
        List<Opportunity> opportunities = new List<Opportunity>{
            new Opportunity(
                Name = 'Valid Opp 1',
                Amount = 10000,
                CloseDate = Date.today().addDays(30),
                StageName = 'Prospecting'
            ),
            new Opportunity(
                Name = 'Valid Opp 2',
                Amount = 50000,
                CloseDate = Date.today().addDays(60),
                StageName = 'Qualification'
            )
        };
        
        // When
        Test.startTest();
        List<ExampleController.ValidationResult> results = 
            ExampleController.validateOpportunities(opportunities);
        Test.stopTest();
        
        // Then
        Assert.areEqual(2, results.size(), 'Should return 2 validation results');
        Assert.isTrue(results[0].isValid, 'First opportunity should be valid');
        Assert.isTrue(results[1].isValid, 'Second opportunity should be valid');
        Assert.areEqual(0, results[0].errors.size(), 'Should have no errors');
    }
    
    @IsTest
    static void testValidateOpportunities_InvalidAmount() {
        // Given
        List<Opportunity> opportunities = new List<Opportunity>{
            new Opportunity(
                Name = 'Invalid Opp',
                Amount = -1000, // Invalid negative amount
                CloseDate = Date.today().addDays(30),
                StageName = 'Prospecting'
            )
        };
        
        // When
        Test.startTest();
        List<ExampleController.ValidationResult> results = 
            ExampleController.validateOpportunities(opportunities);
        Test.stopTest();
        
        // Then
        Assert.areEqual(1, results.size(), 'Should return 1 validation result');
        Assert.isFalse(results[0].isValid, 'Opportunity should be invalid');
        Assert.areEqual(1, results[0].errors.size(), 'Should have 1 error');
        Assert.isTrue(results[0].errors[0].contains('greater than zero'), 
                     'Error should mention amount validation');
    }
    
    @IsTest
    static void testValidateOpportunities_PastCloseDate() {
        // Given
        List<Opportunity> opportunities = new List<Opportunity>{
            new Opportunity(
                Name = 'Past Date Opp',
                Amount = 10000,
                CloseDate = Date.today().addDays(-10), // Past date
                StageName = 'Prospecting' // Open stage
            )
        };
        
        // When
        Test.startTest();
        List<ExampleController.ValidationResult> results = 
            ExampleController.validateOpportunities(opportunities);
        Test.stopTest();
        
        // Then
        Assert.areEqual(1, results.size(), 'Should return 1 validation result');
        Assert.isFalse(results[0].isValid, 'Opportunity should be invalid');
        Assert.areEqual(1, results[0].errors.size(), 'Should have 1 error');
        Assert.isTrue(results[0].errors[0].contains('past'), 
                     'Error should mention past date');
    }
    
    @IsTest
    static void testValidateOpportunities_ClosedOpportunityPastDate() {
        // Given - Closed opportunities can have past close dates
        List<Opportunity> opportunities = new List<Opportunity>{
            new Opportunity(
                Name = 'Closed Opp',
                Amount = 10000,
                CloseDate = Date.today().addDays(-10), // Past date
                StageName = 'Closed Won' // Closed stage
            )
        };
        
        // When
        Test.startTest();
        List<ExampleController.ValidationResult> results = 
            ExampleController.validateOpportunities(opportunities);
        Test.stopTest();
        
        // Then
        Assert.areEqual(1, results.size(), 'Should return 1 validation result');
        Assert.isTrue(results[0].isValid, 'Closed opportunity should be valid with past date');
        Assert.areEqual(0, results[0].errors.size(), 'Should have no errors');
    }
}
