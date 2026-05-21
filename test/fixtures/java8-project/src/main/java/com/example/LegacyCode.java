package com.example;

import javax.xml.bind.JAXBContext;
import javax.ws.rs.GET;
import javax.ws.rs.Path;
import java.util.Date;
import java.util.Vector;
import java.util.Hashtable;

/**
 * Legacy Java 8 code with patterns requiring migration.
 */
@Path("/legacy")
public class LegacyCode {
    
    private Vector<String> items = new Vector<>();
    private Hashtable<String, String> config = new Hashtable<>();
    
    @GET
    public String getCurrentTime() {
        Date now = new Date();
        return "Current time: " + now.toString();
    }
    
    public java.util.Date getDate() {
        return new Date();
    }
    
    public void useSecurityManager() {
        SecurityManager sm = System.getSecurityManager();
        if (sm != null) {
            sm.checkPermission(new RuntimePermission("setSecurityManager"));
        }
    }
}
