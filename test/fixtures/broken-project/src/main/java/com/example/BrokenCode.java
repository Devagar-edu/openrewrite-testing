package com.example;

import java.util.List;
import java.util.ArrayList;

/**
 * Intentionally broken code for testing build failure handling.
 * This code has multiple compilation errors.
 */
public class BrokenCode {
    
    // Error 1: Missing type parameter
    private List items = new ArrayList();
    
    // Error 2: Method with syntax error - missing return statement
    public String getValue() {
        // Missing return statement
    }
    
    // Error 3: Undefined variable reference
    public void processData() {
        String result = undefinedVariable.toString();
        System.out.println(result);
    }
    
    // Error 4: Type mismatch
    public int getNumber() {
        return "not a number";
    }
    
    // Error 5: Missing closing brace for class
    public void anotherMethod() {
        System.out.println("This class is missing a closing brace");
    }
// Missing closing brace }
