
import React, { useEffect, useState } from "react";
import { View, Text, StyleSheet, ScrollView, ActivityIndicator } from "react-native";
import { ProtectedRoute } from "@/components/protected-route";
import { getAllFeedback } from "@/utils/api";
import { useAuth } from "@/contexts/auth";

export default function AiFeedbackHistory() {
  const { token } = useAuth();
  console.log(token)
  const [feedbackList, setFeedbackList] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchFeedback = async () => {
      if (!token) {
        setError("Not authenticated");
        setLoading(false);
        return;
      }
      try {
        setLoading(true);
        const data = await getAllFeedback(token);
        setFeedbackList(Array.isArray(data) ? data : (data.feedback || []));
      } catch (err: any) {
        setError(err.message || "Failed to load feedback");
      } finally {
        setLoading(false);
      }
    };
    fetchFeedback();
  }, [token]);

  return (
    <ProtectedRoute>
      <ScrollView style={styles.container} contentContainerStyle={styles.contentContainer}>
        <Text style={styles.title}>AI Feedback History</Text>
        {loading ? (
          <ActivityIndicator size="large" color="#fff" style={{ marginTop: 40 }} />
        ) : error ? (
          <Text style={styles.error}>{error}</Text>
        ) : feedbackList.length === 0 ? (
          <Text style={styles.placeholder}>No feedback history found.</Text>
        ) : (
          feedbackList.map((entry, idx) => (
            <View key={entry.id || idx} style={styles.feedbackCard}>
              <Text style={styles.feedbackTitle}>{entry.prompt_title || "Untitled Prompt"}</Text>
              <Text style={styles.feedbackScore}>Score: {entry.overall_score ?? "N/A"}</Text>
              {entry.created_at && (
                <Text style={styles.feedbackDate}>{new Date(entry.created_at).toLocaleString()}</Text>
              )}
              {entry.comments && (
                <Text style={styles.feedbackComments}>{entry.comments}</Text>
              )}
            </View>
          ))
        )}
      </ScrollView>
    </ProtectedRoute>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: "#000",
  },
  contentContainer: {
    padding: 24,
  },
  title: {
    color: "#fff",
    fontSize: 28,
    fontWeight: "bold",
    marginBottom: 20,
    textAlign: "center",
  },
  placeholder: {
    color: "#aaa",
    fontSize: 16,
    textAlign: "center",
    marginTop: 40,
  },
  error: {
    color: "#ff4444",
    fontSize: 16,
    textAlign: "center",
    marginTop: 40,
  },
  feedbackCard: {
    backgroundColor: "#181818",
    borderRadius: 10,
    padding: 16,
    marginBottom: 16,
  },
  feedbackTitle: {
    color: "#fff",
    fontSize: 18,
    fontWeight: "bold",
    marginBottom: 4,
  },
  feedbackScore: {
    color: "#fff",
    fontSize: 16,
    marginBottom: 2,
  },
  feedbackDate: {
    color: "#aaa",
    fontSize: 12,
    marginBottom: 2,
  },
  feedbackComments: {
    color: "#ccc",
    fontSize: 14,
    marginTop: 4,
  },
});
