/**
 * @description Example Controller class for 2GP Package Development
 * @author Your Name
 * @date 2024
 */
public with sharing class ExampleController {
    
    /**
     * @description Retrieves account records with related contacts
     * @param accountIds Set of Account IDs to query
     * @return List of Account records with Contacts
     */
    @AuraEnabled(cacheable=true)
    public static List<Account> getAccountsWithContacts(Set<Id> accountIds) {
        try {
            return [
                SELECT Id, Name, Type, Industry, Phone, Website,
                       (SELECT Id, FirstName, LastName, Email, Phone 
                        FROM Contacts 
                        WHERE Email != null 
                        ORDER BY LastName, FirstName)
                FROM Account 
                WHERE Id IN :accountIds 
                WITH USER_MODE
                ORDER BY Name
            ];
        } catch (Exception e) {
            throw new AuraHandledException('Error retrieving accounts: ' + e.getMessage());
        }
    }
    
    /**
     * @description Creates a new opportunity for an account
     * @param accountId The Account ID
     * @param opportunityName Name of the opportunity
     * @param amount Opportunity amount
     * @param closeDate Target close date
     * @return Id of the created opportunity
     */
    @AuraEnabled
    public static Id createOpportunity(Id accountId, String opportunityName, 
                                     Decimal amount, Date closeDate) {
        try {
            Opportunity opp = new Opportunity(
                AccountId = accountId,
                Name = opportunityName,
                Amount = amount,
                CloseDate = closeDate,
                StageName = 'Prospecting',
                Type = 'New Customer'
            );
            
            insert as user opp;
            return opp.Id;
            
        } catch (Exception e) {
            throw new AuraHandledException('Error creating opportunity: ' + e.getMessage());
        }
    }
    
    /**
     * @description Validates business rules for opportunity updates
     * @param opportunities List of opportunities to validate
     * @return List of validation results
     */
    public static List<ValidationResult> validateOpportunities(List<Opportunity> opportunities) {
        List<ValidationResult> results = new List<ValidationResult>();
        
        for (Opportunity opp : opportunities) {
            ValidationResult result = new ValidationResult();
            result.recordId = opp.Id;
            result.isValid = true;
            result.errors = new List<String>();
            
            // Business rule: Amount must be positive
            if (opp.Amount != null && opp.Amount <= 0) {
                result.isValid = false;
                result.errors.add('Opportunity amount must be greater than zero');
            }
            
            // Business rule: Close date cannot be in the past for open opportunities
            if (opp.CloseDate < Date.today() && !isClosed(opp.StageName)) {
                result.isValid = false;
                result.errors.add('Close date cannot be in the past for open opportunities');
            }
            
            results.add(result);
        }
        
        return results;
    }
    
    /**
     * @description Checks if opportunity stage is closed
     * @param stageName The stage name to check
     * @return True if stage is closed
     */
    private static Boolean isClosed(String stageName) {
        return stageName == 'Closed Won' || stageName == 'Closed Lost';
    }
    
    /**
     * @description Inner class for validation results
     */
    public class ValidationResult {
        @AuraEnabled public Id recordId { get; set; }
        @AuraEnabled public Boolean isValid { get; set; }
        @AuraEnabled public List<String> errors { get; set; }
    }
}
