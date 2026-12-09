package com.example.credit;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;

/** Minimal Java 17 integration client for the Python scoring API. */
public final class CreditRiskClient {
  public static void main(String[] args) throws Exception {
    String body = "{\"annual_revenue\":800000,\"revenue_growth\":-0.2,\"debt_to_ebitda\":7.0,\"cash_months\":1.0,\"payment_delay_days\":70,\"years_trading\":2.0,\"industry\":\"retail\",\"region\":\"north\"}";
    HttpRequest request = HttpRequest.newBuilder(URI.create("http://localhost:8000/v1/score"))
        .timeout(Duration.ofSeconds(5)).header("Content-Type", "application/json")
        .POST(HttpRequest.BodyPublishers.ofString(body)).build();
    HttpResponse<String> response = HttpClient.newHttpClient().send(request, HttpResponse.BodyHandlers.ofString());
    if (response.statusCode() / 100 != 2) throw new IllegalStateException("Scoring failed: " + response.statusCode());
    System.out.println(response.body());
  }
}
