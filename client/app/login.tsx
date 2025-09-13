import React, { useState } from "react";
import { View, Text, TextInput, TouchableOpacity, StyleSheet, Alert } from "react-native";
import { useRouter } from "expo-router";
import { loginUser, getProfile } from "@/utils/api"; // your API utils
import { Stack } from "expo-router";
import { useAuth } from "@/contexts/auth";


export default function Login() {
  const router = useRouter();
  const { login } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);

  const handleLogin = async () => {
    if (!email || !password) return Alert.alert("Error", "Please enter email and password");
    try {
      setLoading(true);
      const loginData = await loginUser({ email, password });
      console.log("Logged in user:", loginData);
      
      // Get user profile data
      const profileData = await getProfile(loginData.access_token);
      
      // Save token and user data
      await login(loginData.access_token, {
        id: profileData.id,
        email: profileData.email,
        name: profileData.name,
        location: profileData.location?.city,
        total_videos: profileData.total_videos,
        average_score: profileData.average_score,
      });
      
      // Navigate to main app
      router.replace("/"); 
    } catch (err: any) {
      Alert.alert("Login Failed", err.message || "Unknown error");
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
    <Stack.Screen options={{ headerBackTitle: "back" }} />
    <View style={styles.container}>
      <Text style={styles.title}>Login</Text>

      <TextInput
        style={styles.input}
        placeholder="Email"
        placeholderTextColor="#aaa"
        keyboardType="email-address"
        autoCapitalize="none"
        value={email}
        onChangeText={setEmail}
      />

      <TextInput
        style={styles.input}
        placeholder="Password"
        placeholderTextColor="#aaa"
        secureTextEntry
        value={password}
        onChangeText={setPassword}
      />

      <TouchableOpacity style={styles.button} onPress={handleLogin} disabled={loading}>
        <Text style={styles.buttonText}>{loading ? "Logging in..." : "Login"}</Text>
      </TouchableOpacity>

      <TouchableOpacity onPress={() => router.replace("/register")}>
        <Text style={styles.link}>Don't have an account? Register</Text>
      </TouchableOpacity>
    </View>
    </>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: "#000",
    justifyContent: "center",
    padding: 20,
  },
  title: {
    color: "#fff",
    fontSize: 36,
    fontWeight: "bold",
    textAlign: "center",
    marginBottom: 40,
  },
  input: {
    backgroundColor: "#111",
    color: "#fff",
    padding: 16,
    borderRadius: 12,
    marginBottom: 20,
  },
  button: {
    backgroundColor: "#fff",
    padding: 16,
    borderRadius: 12,
    alignItems: "center",
    marginBottom: 12,
  },
  buttonText: {
    color: "#000",
    fontWeight: "bold",
    fontSize: 18,
  },
  link: {
    color: "#fff",
    textAlign: "center",
    marginTop: 12,
    textDecorationLine: "underline",
  },
});
