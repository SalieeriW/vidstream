package database;

import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;

/**
 * Database connection manager for Practica 5 REST service.
 * Uses Derby Network Server. Host and port can be configured via environment variables.
 */
public class DatabaseManager {

    // Get Derby host from environment variable, default to localhost
    private static final String DERBY_HOST = System.getenv("DERBY_HOST") != null 
        ? System.getenv("DERBY_HOST") : "localhost";
    // Get Derby port from environment variable, default to 1527
    private static final String DERBY_PORT = System.getenv("DERBY_PORT") != null 
        ? System.getenv("DERBY_PORT") : "1527";
    
    private static final String DB_URL = "jdbc:derby://" + DERBY_HOST + ":" + DERBY_PORT + "/pr5;create=true";
    // Try both driver class names for compatibility
    private static final String DB_DRIVER = "org.apache.derby.jdbc.ClientDriver";
    private static final String DB_DRIVER_ALT = "org.apache.derby.client.ClientAutoloadedDriver";

    /**
     * Obtain a new database connection.
     */
    public static Connection getConnection() throws SQLException, ClassNotFoundException {
        // Try the primary driver first
        try {
            Class.forName(DB_DRIVER);
        } catch (ClassNotFoundException e) {
            // Fall back to alternative driver name
            try {
                Class.forName(DB_DRIVER_ALT);
            } catch (ClassNotFoundException e2) {
                // If both fail, try without explicit class loading (JDBC 4.0+ auto-loading)
                System.out.println("Warning: Could not load Derby driver explicitly, relying on auto-loading");
            }
        }
        return DriverManager.getConnection(DB_URL);
    }

    public static void closeConnection(Connection connection) {
        if (connection != null) {
            try {
                connection.close();
            } catch (SQLException e) {
                System.err.println("Error closing connection: " + e.getMessage());
            }
        }
    }

    public static void closeStatement(PreparedStatement statement) {
        if (statement != null) {
            try {
                statement.close();
            } catch (SQLException e) {
                System.err.println("Error closing statement: " + e.getMessage());
            }
        }
    }

    public static void closeResultSet(ResultSet resultSet) {
        if (resultSet != null) {
            try {
                resultSet.close();
            } catch (SQLException e) {
                System.err.println("Error closing result set: " + e.getMessage());
            }
        }
    }
}
