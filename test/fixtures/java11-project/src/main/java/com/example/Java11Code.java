package com.example;

import javax.xml.bind.JAXBContext;
import java.util.ArrayList;
import java.util.HashMap;
import java.time.LocalDateTime;

/**
 * Java 11 code with some modern features but still using javax.
 */
public class Java11Code {
    
    private ArrayList<String> items = new ArrayList<>();
    private HashMap<String, String> config = new HashMap<>();
    
    public String getCurrentTime() {
        // Java 11 can use java.time API
        LocalDateTime now = LocalDateTime.now();
        return "Current time: " + now.toString();
    }
    
    public void useJaxb() throws Exception {
        // Still using javax.xml.bind which needs migration to jakarta
        JAXBContext context = JAXBContext.newInstance(Java11Code.class);
    }
    
    public String processText(String input) {
        // Java 11 String methods
        return input.strip().repeat(2);
    }
}
