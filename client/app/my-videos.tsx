import React, { useEffect, useState } from "react";
import { View, Text, StyleSheet, ScrollView, ActivityIndicator } from "react-native";
import { ProtectedRoute } from "@/components/protected-route";
import { getMyVideos } from "@/utils/api";
import { useAuth } from "@/contexts/auth";

export default function MyVideos() {
  const { token } = useAuth();
  const [videos, setVideos] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchVideos = async () => {
      if (!token) {
        setError("Not authenticated");
        setLoading(false);
        return;
      }
      try {
        setLoading(true);
        const data = await getMyVideos(token);
        setVideos(Array.isArray(data) ? data : (data.videos || []));
      } catch (err: any) {
        setError(err.message || "Failed to load videos");
      } finally {
        setLoading(false);
      }
    };
    fetchVideos();
  }, [token]);

  return (
    <ProtectedRoute>
      <ScrollView style={styles.container} contentContainerStyle={styles.contentContainer}>
        <Text style={styles.title}>My Videos</Text>
        {loading ? (
          <ActivityIndicator size="large" color="#fff" style={{ marginTop: 40 }} />
        ) : error ? (
          <Text style={styles.error}>{error}</Text>
        ) : videos.length === 0 ? (
          <Text style={styles.placeholder}>No videos found.</Text>
        ) : (
          videos.map((video, idx) => (
            <View key={video.id || idx} style={styles.videoCard}>
              <Text style={styles.videoTitle}>{video.prompt_title || "Untitled Video"}</Text>
              {video.created_at && (
                <Text style={styles.videoDate}>{new Date(video.created_at).toLocaleString()}</Text>
              )}
              {video.status && (
                <Text style={styles.videoStatus}>Status: {video.status}</Text>
              )}
              {video.url && (
                <Text style={styles.videoUrl}>URL: {video.url}</Text>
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
  videoCard: {
    backgroundColor: "#181818",
    borderRadius: 10,
    padding: 16,
    marginBottom: 16,
  },
  videoTitle: {
    color: "#fff",
    fontSize: 18,
    fontWeight: "bold",
    marginBottom: 4,
  },
  videoDate: {
    color: "#aaa",
    fontSize: 12,
    marginBottom: 2,
  },
  videoStatus: {
    color: "#fff",
    fontSize: 14,
    marginBottom: 2,
  },
  videoUrl: {
    color: "#ccc",
    fontSize: 12,
    marginTop: 4,
  },
});
