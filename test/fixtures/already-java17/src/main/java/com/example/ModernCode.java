package com.example;

import jakarta.xml.bind.JAXBContext;
import java.time.LocalDateTime;
import java.time.Instant;
import java.util.ArrayList;
import java.util.HashMap;

/**
 * Modern Java 17 code - already migrated.
 */
public class ModernCode {
    
    private ArrayList<String> items = new ArrayList<>();
    private HashMap<String, String> config = new HashMap<>();
    
    public String getCurrentTime() {
        LocalDateTime now = LocalDateTime.now();
        return "Current time: " + now.toString();
    }
    
    public Instant getInstant() {
        return Instant.now();
    }
}
