package main

import (
	"bytes"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"testing"

	"github.com/alicebob/miniredis/v2"
	"github.com/redis/go-redis/v9"
)

func TestPostEvent_ValidEvent(t *testing.T) {
	// Valid event with required fields
	payload := `{"timestamp":"2024-01-01T12:00:00Z","level":"info","message":"test event"}`

	req := httptest.NewRequest("POST", "/events", bytes.NewBufferString(payload))
	req.Header.Set("Content-Type", "application/json")
	w := httptest.NewRecorder()

	handler := setupRouter()
	handler.ServeHTTP(w, req)

	if w.Code != http.StatusOK {
		t.Errorf("Expected status 200, got %d", w.Code)
	}
}

func TestPostEvent_InvalidJSON(t *testing.T) {
	// Malformed JSON should return 400
	payload := `{"timestamp":"2024-01-01T12:00:00Z","level":"info","message":}`

	req := httptest.NewRequest("POST", "/events", bytes.NewBufferString(payload))
	req.Header.Set("Content-Type", "application/json")
	w := httptest.NewRecorder()

	handler := setupRouter()
	handler.ServeHTTP(w, req)

	if w.Code != http.StatusBadRequest {
		t.Errorf("Expected status 400, got %d", w.Code)
	}
}

func TestPostEvent_MissingFields(t *testing.T) {
	// Missing required field (no message) should return 400
	payload := `{"timestamp":"2024-01-01T12:00:00Z","level":"info"}`

	req := httptest.NewRequest("POST", "/events", bytes.NewBufferString(payload))
	req.Header.Set("Content-Type", "application/json")
	w := httptest.NewRecorder()

	handler := setupRouter()
	handler.ServeHTTP(w, req)

	if w.Code != http.StatusBadRequest {
		t.Errorf("Expected status 400, got %d", w.Code)
	}
}

func TestPostEvent_WrongMethod(t *testing.T) {
	// Test that non-POST methods return 405 Method Not Allowed
	req := httptest.NewRequest("GET", "/events", nil)
	w := httptest.NewRecorder()

	handler := setupRouter()
	handler.ServeHTTP(w, req)

	if w.Code != http.StatusMethodNotAllowed {
		t.Errorf("Expected status 405, got %d", w.Code)
	}
}

func TestPostEvent_WritesToRedis(t *testing.T) {
	// Setup miniredis - a mock Redis server for testing
	mr, err := miniredis.Run()
	if err != nil {
		t.Fatalf("Failed to start miniredis: %v", err)
	}
	defer mr.Close()

	// Configure our Redis client to use the test server
	redisClient = redis.NewClient(&redis.Options{
		Addr: mr.Addr(),
	})
	defer redisClient.Close()

	// Post a valid event
	payload := `{"timestamp":"2024-01-01T12:00:00Z","level":"info","message":"test event"}`
	req := httptest.NewRequest("POST", "/events", bytes.NewBufferString(payload))
	req.Header.Set("Content-Type", "application/json")
	w := httptest.NewRecorder()

	handler := setupRouter()
	handler.ServeHTTP(w, req)

	// Verify HTTP response is 200
	if w.Code != http.StatusOK {
		t.Errorf("Expected status 200, got %d", w.Code)
	}

	// Verify the event was written to Redis
	result, err := redisClient.LRange(ctx, "events", 0, -1).Result()
	if err != nil {
		t.Fatalf("Failed to read from Redis: %v", err)
	}

	if len(result) != 1 {
		t.Fatalf("Expected 1 event in Redis, got %d", len(result))
	}

	// Verify the JSON format is correct
	var storedEvent Event
	if err := json.Unmarshal([]byte(result[0]), &storedEvent); err != nil {
		t.Fatalf("Failed to unmarshal stored event: %v", err)
	}

	if storedEvent.Timestamp != "2024-01-01T12:00:00Z" {
		t.Errorf("Expected timestamp '2024-01-01T12:00:00Z', got '%s'", storedEvent.Timestamp)
	}
	if storedEvent.Level != "info" {
		t.Errorf("Expected level 'info', got '%s'", storedEvent.Level)
	}
	if storedEvent.Message != "test event" {
		t.Errorf("Expected message 'test event', got '%s'", storedEvent.Message)
	}
}
