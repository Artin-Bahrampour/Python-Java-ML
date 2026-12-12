package com.example.portfolio;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;

/** Java 17 client for the Python portfolio decision endpoint. */
public final class PortfolioMonitorClient {
  public static void main(String[] args) throws Exception {
    String json = "{\"loan_amount\":30000,\"annual_income\":80000,\"debt_ratio\":0.45,\"credit_history_years\":7,\"late_payments_12m\":2,\"utilization\":0.65,\"employment_months\":36,\"product\":\"revolving\",\"region\":\"north\"}";
    HttpRequest request = HttpRequest.newBuilder(URI.create("http://localhost:8000/v1/score"))
      .timeout(Duration.ofSeconds(5)).header("Content-Type", "application/json")
      .POST(HttpRequest.BodyPublishers.ofString(json)).build();
    HttpResponse<String> result = HttpClient.newHttpClient().send(request, HttpResponse.BodyHandlers.ofString());
    if (result.statusCode() / 100 != 2) throw new IllegalStateException("API returned " + result.statusCode());
    System.out.println(result.body());
  }
}
