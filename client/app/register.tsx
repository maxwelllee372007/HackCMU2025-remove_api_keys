// app/screens/RegisterScreen.tsx
import React, { useState } from "react";
import { View, Text, TextInput, TouchableOpacity, StyleSheet, Alert } from "react-native";
import { useRouter } from "expo-router";
import { registerUser } from "@/utils/api"; // your API utils
import { Stack } from "expo-router";
import { useAuth } from "@/contexts/auth";


export default function Register() {
  const router = useRouter();
  const { login } = useAuth();
  const [username, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);

  const handleRegister = async () => {
    if (!email || !password || !username) return Alert.alert("Error", "Please fill in all fields");
    try {
      setLoading(true);
      const registrationData = await registerUser({ 
        name: username, 
        email, 
        password, 
        location: {
          latitude: 40.7128,
          longitude: -74.0060,
          city: "Pittsburgh",
          country: "USA"
        }
      });
      console.log("Registered user:", registrationData);
      
      // Auto-login after successful registration
      await login(registrationData.access_token, {
        id: "new-user", // Will be updated on first profile fetch
        email: email,
        name: username,
        location: "Pittsburgh, PA",
        total_videos: 0,
        average_score: 0,
      });
      
      Alert.alert("Success", "Registration successful! Welcome to SPEAK UP!", [
        { text: "OK", onPress: () => router.replace("/") }
      ]);
    } catch (err: any) {
      Alert.alert("Registration Failed", err.message || "Unknown error");
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
    <Stack.Screen options={{ headerBackTitle: "back" }} />
    <View style={styles.container}>
      <Text style={styles.title}>Register</Text>

      <TextInput
        style={styles.input}
        placeholder="Username"
        placeholderTextColor="#aaa"
        autoCapitalize="none"
        value={username}
        onChangeText={setName}
      />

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

      <TouchableOpacity style={styles.button} onPress={handleRegister} disabled={loading}>
        <Text style={styles.buttonText}>{loading ? "Registering..." : "Register"}</Text>
      </TouchableOpacity>

      <TouchableOpacity onPress={() => router.replace("/login")}>
        <Text style={styles.link}>Already have an account? Login</Text>
      </TouchableOpacity>
    </View>
    </>
  );
}

// Use the same styles as LoginScreen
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
