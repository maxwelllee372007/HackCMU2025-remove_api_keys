import React, { useState, useEffect } from "react";
import { Text, View, TouchableOpacity, StyleSheet, ScrollView, Alert } from "react-native";
import { useRouter } from "expo-router";
import { IconSymbol } from "@/components/ui/icon-symbol";
import { useAuth } from "@/contexts/auth";
import { ProtectedRoute } from "@/components/protected-route";
import { getProfile, getMyVideos, getFeedbackSummary } from "@/utils/api";
import { get } from "react-native/Libraries/TurboModule/TurboModuleRegistry";

interface UserProfile {
  username: string;
  email: string;
  location: string;
  created_at: string;
}

interface UserStats {
  total_videos: number;
  avg_score: number;
  practice_streak: number;
  total_practice_time: number;
  attempts: number;
  completed: boolean;
}

export default function Profile() {
  const router = useRouter();
  const { user, token, logout } = useAuth();
  const [userProfile, setUserProfile] = useState<UserProfile | null>(null);
  const [userStats, setUserStats] = useState<UserStats | null>(null);
  const [myVideos, setMyVideos] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  interface FeedbackEntry {
    prompt_title: string;
    overall_score: number;
    // add other fields if needed
  }

  interface FeedbackSummary {
    recent_feedback: FeedbackEntry[];
    // add other fields if needed
  }

  const [history, setHistory] = useState<FeedbackSummary>({ recent_feedback: [] });

  useEffect(() => {
    loadProfileData();
  }, [token]);

  const loadProfileData = async () => {
    if (!token) {
      setLoading(false);
      return;
    }

    try {
      setLoading(true);
      
      // Fetch user profile data from API
      const profileData = await getProfile(token);
      setUserProfile({
        username: profileData.name,
        email: profileData.email,
        location: profileData.location?.city || "Location not set",
        created_at: profileData.created_at
      });
      
      setUserStats({
        total_videos: profileData.total_videos || 0,
        avg_score: profileData.average_score || 0,
        practice_streak: 0, // This would need to be calculated or added to API
        total_practice_time: 0, // This would need to be calculated or added to API
        attempts: 0, // add to api
        completed: false // add to api
      });

      // Fetch user's videos
      const videosData = await getMyVideos(token);
      setMyVideos(videosData);

      const history = await getFeedbackSummary(token!);
      setHistory(history);
      
    } catch (error) {
      console.error("Error loading profile:", error);
      // Fallback to user context data if API fails
      if (user) {
        setUserProfile({
          username: user.name,
          email: user.email,
          location: user.location || "Location not set",
          created_at: new Date().toISOString()
        });
        
        setUserStats({
          total_videos: user.total_videos || 0,
          avg_score: user.average_score || 0,
          practice_streak: 0,
          total_practice_time: 0,
          attempts: 0,
          completed: false
        });
      }
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = () => {
    Alert.alert(
      "Logout",
      "Are you sure you want to logout?",
      [
        { text: "Cancel", style: "cancel" },
        {
          text: "Logout",
          style: "destructive",
          onPress: async () => {
            await logout();
            router.replace("/login");
          }
        }
      ]
    );
  };

  const handleViewMyVideos = () => {
    Alert.alert(
      "My Videos", 
      `You have ${myVideos.length} videos recorded.\n\nFeatures to show:\n• Video thumbnails\n• AI feedback scores\n• Recording dates\n• Feedback details`,
      [{ text: "OK"  }]
    );
  };

  const displayFeedbackModal = (id) => {
    // Placeholder for future modal implementation
  }

  const handleGetAiHistory = () => {

    const feedBack = history["recent_feedback"];
    console.log("Feedback history:", feedBack);

    if (feedBack.length === 0) {
      Alert.alert("Feedback Summary", "No feedback history found.");
      return;
    }
    const summary = feedBack.map((entry, idx) => {
      return `${idx + 1}. ${entry.prompt_title}: ${entry.overall_score}`;
    }).join('\n');
    Alert.alert(
      "Feedback Summary",
      summary,
      [{ text: "OK" }, { text: "More", onPress: () => displayFeedbackModal(0) }]
    );
  };


  if (loading) {
    return (
      <View style={styles.container}>
        <View style={styles.loadingContainer}>
          <Text style={styles.loadingText}>Loading...</Text>
        </View>
      </View>
    );
  }

  return (
    <ProtectedRoute>
      <ScrollView style={styles.container} contentContainerStyle={styles.contentContainer}>
        {/* Profile Header */}
        <View style={styles.profileHeader}>
          <View style={styles.avatarContainer}>
            <View style={styles.avatar}>
              <IconSymbol name="person.fill" size={60} color="#000" />
            </View>
          </View>
          
          <Text style={styles.username}>{userProfile?.username || "User"}</Text>
          <Text style={styles.email}>{userProfile?.email}</Text>
          <Text style={styles.location}>📍 {userProfile?.location}</Text>
          <Text style={styles.joinDate}>
            Member since {new Date(userProfile?.created_at || "").toLocaleDateString()}
          </Text>
        </View>

        {/* Statistics Section */}
        <View style={styles.statsContainer}>
          <Text style={styles.sectionTitle}>Your Progress</Text>
          <View style={styles.statsGrid}>
            <View style={styles.statCard}>
              <Text style={styles.statNumber}>{userStats?.total_videos || 0}</Text>
              <Text style={styles.statLabel}>Videos</Text>
            </View>
            
            <View style={styles.statCard}>
              <Text style={styles.statNumber}>{userStats?.avg_score || 0}</Text>
              <Text style={styles.statLabel}>Avg Score</Text>
            </View>
            
            <View style={styles.statCard}>
              <Text style={styles.statNumber}>{userStats?.practice_streak || 0}</Text>
              <Text style={styles.statLabel}>Day Streak*</Text>
            </View>
            
            <View style={styles.statCard}>
              <Text style={styles.statNumber}>{userStats?.total_practice_time || 0}m</Text>
              <Text style={styles.statLabel}>Practice Time*</Text>
            </View>
          </View>
          <Text style={styles.apiNote}>*Features pending API integration</Text>
        </View>

        {/* Quick Actions */}
        <View style={styles.actionsContainer}>
          <TouchableOpacity
            style={styles.actionButton}
            onPress={() => router.push("/my-videos")}
          >
            <IconSymbol name="paperplane.fill" size={20} color="#000" />
            <Text style={styles.actionButtonText}>View My Videos ({myVideos.length})</Text>
          </TouchableOpacity>
          
          <TouchableOpacity
            style={styles.actionButton}
            onPress={() => router.push("/ai-feedback-history")}
          >
            <IconSymbol name="chevron.left.forwardslash.chevron.right" size={20} color="#000" />
            <Text style={styles.actionButtonText}>AI Feedback History</Text>
          </TouchableOpacity>
          
          <TouchableOpacity style={styles.actionButton}>
            <IconSymbol name="chevron.right" size={20} color="#000" />
            <Text style={styles.actionButtonText}>Edit Profile</Text>
          </TouchableOpacity>
        </View>

        {/* Logout Button */}
        <View style={styles.logoutContainer}>
          <TouchableOpacity style={styles.logoutButton} onPress={handleLogout}>
            <Text style={styles.logoutButtonText}>Logout</Text>
          </TouchableOpacity>
        </View>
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
    paddingBottom: 40,
  },
  loadingContainer: {
    flex: 1,
    justifyContent: "center",
    alignItems: "center",
  },
  loadingText: {
    color: "#fff",
    fontSize: 18,
  },
  profileHeader: {
    alignItems: "center",
    paddingTop: 60,
    paddingHorizontal: 20,
    paddingBottom: 30,
  },
  avatarContainer: {
    marginBottom: 20,
  },
  avatar: {
    width: 120,
    height: 120,
    backgroundColor: "#fff",
    borderRadius: 60,
    justifyContent: "center",
    alignItems: "center",
    marginBottom: 16,
  },
  username: {
    color: "#fff",
    fontSize: 28,
    fontWeight: "bold",
    marginBottom: 8,
  },
  email: {
    color: "#aaa",
    fontSize: 16,
    marginBottom: 4,
  },
  location: {
    color: "#aaa",
    fontSize: 14,
    marginBottom: 4,
  },
  joinDate: {
    color: "#666",
    fontSize: 12,
  },
  sectionTitle: {
    color: "#fff",
    fontSize: 24,
    fontWeight: "bold",
    marginBottom: 20,
  },
  statsContainer: {
    paddingHorizontal: 20,
    marginBottom: 30,
  },
  statsGrid: {
    flexDirection: "row",
    flexWrap: "wrap",
    justifyContent: "space-between",
  },
  statCard: {
    width: "48%",
    backgroundColor: "#111",
    padding: 20,
    borderRadius: 12,
    alignItems: "center",
    marginBottom: 12,
  },
  statNumber: {
    color: "#fff",
    fontSize: 32,
    fontWeight: "bold",
    marginBottom: 4,
  },
  statLabel: {
    color: "#aaa",
    fontSize: 14,
  },
  apiNote: {
    color: "#666",
    fontSize: 12,
    textAlign: "center",
    marginTop: 10,
  },
  actionsContainer: {
    paddingHorizontal: 20,
    marginBottom: 30,
  },
  actionButton: {
    backgroundColor: "#fff",
    flexDirection: "row",
    alignItems: "center",
    padding: 16,
    borderRadius: 12,
    marginBottom: 12,
  },
  actionButtonText: {
    color: "#000",
    fontSize: 16,
    fontWeight: "600",
    marginLeft: 12,
  },
  logoutContainer: {
    paddingHorizontal: 20,
  },
  logoutButton: {
    borderWidth: 2,
    borderColor: "#ff4444",
    padding: 16,
    borderRadius: 12,
    alignItems: "center",
  },
  logoutButtonText: {
    color: "#ff4444",
    fontSize: 16,
    fontWeight: "bold",
  },
});
