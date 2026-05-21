package com.example;

import java.security.AccessController;
import java.security.PrivilegedAction;
import java.util.Stack;

/**
 * Example with deprecated security APIs and Stack usage.
 */
public class SecurityExample {
    
    private Stack<String> operationStack = new Stack<>();
    
    public void performPrivilegedAction() {
        AccessController.doPrivileged(new PrivilegedAction<Void>() {
            @Override
            public Void run() {
                System.out.println("Privileged operation");
                return null;
            }
        });
    }
    
    public void useStack() {
        operationStack.push("operation1");
        String op = operationStack.pop();
    }
}
