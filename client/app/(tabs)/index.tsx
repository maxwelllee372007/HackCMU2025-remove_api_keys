const viewabilityConfig = {
  itemVisiblePercentThreshold: 80,
};
import { useVideoPlayer, VideoView } from 'expo-video';
import { useEvent } from 'expo';
import React, { useRef, useEffect, useState } from 'react';
import { Platform, StyleSheet, TouchableOpacity, FlatList, Dimensions , Animated} from 'react-native';
import { Text, View, Button } from "react-native";
import { LinearGradient } from 'expo-linear-gradient';
import { getProfile, getRecordingStatus, getRandomVideos} from "@/utils/api";
import { useRouter } from "expo-router";
import { useAuth } from "@/contexts/auth";
import { useBottomTabBarHeight } from '@react-navigation/bottom-tabs';
import { get } from 'react-native/Libraries/TurboModule/TurboModuleRegistry';

const { height: screenHeight } = Dimensions.get('window');



const {height, width} = Dimensions.get('window');



function VideoItem({ item, index, currentIndex }) {
  const uri = item.video_url;
  console.log(uri);
  const player = useVideoPlayer(uri, (player) => {
    player.loop = true;
    if (index === currentIndex) {
      player.replay();
    } else {
      player.pause()
    }
  });

  useEffect(() => {
    if (index === currentIndex) {
      player.replay();
    } else {
      player.pause();
    }
  }, [currentIndex, index, player]);

  return (
    <View style={styles.videoContainer}>
      <VideoView
        style={styles.video}
        player={player}
        allowsFullscreen
        allowsPictureInPicture
      />
    </View>
  );
}


export default function HomeScreen() {
  const router = useRouter();
  const { token, isAuthenticated, isLoading } = useAuth();
  const [currentIndex, setCurrentIndex] = useState(0);
  const [hasSubmittedVideos, setHasSubmittedVideos] = useState<boolean | null>(null);
  const [recordingStatusLoading, setRecordingStatusLoading] = useState(true);
  const [videoList, setVideoList] = useState<Array<any>>([]);
  const bottomHeight = useBottomTabBarHeight();
  
  // Animated gradient values
  const gradientAnimation = useRef(new Animated.Value(0)).current;

  const onViewableItemsChanged = useRef(({ viewableItems }) => {
    if (viewableItems.length > 0 && viewableItems[0].index !== null && viewableItems[0].index !== undefined) {
      setCurrentIndex(viewableItems[0].index);
    }
  }).current;

  // Start gradient animation
  useEffect(() => {
    const startAnimation = () => {
      Animated.loop(
        Animated.sequence([
          Animated.timing(gradientAnimation, {
            toValue: 1,
            duration: 1500,
            useNativeDriver: true,
          }),
          Animated.timing(gradientAnimation, {
            toValue: 0,
            duration: 1500,
            useNativeDriver: true,
          }),
        ])
      ).start();
    };
    startAnimation();
  }, []);

  // Check if user has submitted any videos
  useEffect(() => {
    const checkRecordingStatus = async () => {
      if (isAuthenticated && token) {
        setRecordingStatusLoading(true);
  
        try {
          const response = await getRandomVideos(token, 5, true);
          console.log("video list", response);
          setVideoList(response || []);
        } catch (error) {
          console.error("Error fetching videos:", error);
        }
        
       
        try {
          const status = await getRecordingStatus(token);
          console.log('Recording status:', status);
          setHasSubmittedVideos(status?.has_recorded_today ?? false);
        } catch (err) {
          setHasSubmittedVideos(false);
        } finally {
          setRecordingStatusLoading(false);
        }
      }
    };
    checkRecordingStatus();
  }, [isAuthenticated, token]);

  
  
  if (!isAuthenticated || !token) {
    return (
        <View style={styles.container}>
         <Text style={[styles.name, {marginBottom: -30}]}>SPEAK</Text>
         <Text style={[styles.name, {marginBottom: 20}]}>UP</Text>
        {/* Large center text */}
        <Text style={styles.title}>Learn to Speak</Text>

        {/* Buttons container */}
        <View style={styles.buttonContainer}>
          <TouchableOpacity
            style={[styles.button, styles.registerButton]}
            onPress={() => router.push("/register")}
          >
            <Text style={styles.buttonText}>Register</Text>
          </TouchableOpacity>

          <TouchableOpacity
            style={[styles.button, styles.registerButton]}
            onPress={() => router.push("/login")}
          >
            <Text style={styles.buttonText}>Login</Text>
          </TouchableOpacity>
        </View>
      </View>
    );
  }

  
  // check if user has submitted any videos

  
  

  if (!hasSubmittedVideos) {
    return (
      <View style={styles.container}>
        <Text style={styles.title}>Welcome Back!</Text>
        <Text style={{color: "#fff", fontSize: 18, textAlign: "center", marginBottom: 20}}>
          It looks like you haven't submitted any videos yet. Start practicing by recording yourself!
        </Text>
        <Animated.View
          style={[
            styles.recordButtonContainer,
            {
              transform: [{
                scale: gradientAnimation.interpolate({
                  inputRange: [0, 1],
                  outputRange: [1, 1.05],
                })
              }]
            }
          ]}
        >
          <TouchableOpacity
            onPress={() => router.push('/record')}
          >
            <LinearGradient
              colors={['#FFD700', '#FFA500', '#FF8C00']}
              start={{ x: 0, y: 0 }}
              end={{ x: 1, y: 1 }}
              style={styles.recordButtonGradient}
            >
              <Text style={styles.recordButtonText}>Respond to the prompt</Text>
            </LinearGradient>
          </TouchableOpacity>
        </Animated.View>
      </View>
    );
  }

  // Shuffle the array once when component mounts
  // const [shuffledVideos] = useState(() => {
  //   const shuffled = [...videoList];
  //   return shuffled.sort(() => Math.random() - 0.5);
  // });

  return (
    <View style={[styles.flatListContainer, {marginBottom: -bottomHeight}]}>
      <FlatList
        pagingEnabled
        snapToInterval={(Platform.OS == "android" ? height - bottomHeight : height)}
        decelerationRate="fast"
        initialNumToRender={1}
        showsVerticalScrollIndicator={false}
        data={videoList}
        renderItem={({ item, index }) => (
          <VideoItem item={item} index={index} currentIndex={currentIndex} />
        )}
        onViewableItemsChanged={onViewableItemsChanged}
        viewabilityConfig={viewabilityConfig}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  flatListContainer: {
    flex: 1,
    backgroundColor: '#0D0D0D', // Adjust for tab bar height
  },
  videoContainer: {
    width: '100%',
    height: screenHeight,
    justifyContent: 'center',
    alignItems: 'center',
    backgroundColor: '#0D0D0D',
  },
  video: {
    width: '100%',
    height: '100%',
  },
  container: {
    flex: 1,
    backgroundColor: '#0D0D0D',
    justifyContent: 'center',
    alignItems: 'center',
    padding: 20,
  },
  name: {
    color: "#fff", // white text
    fontSize: 96,
    fontWeight: "bold",
    textAlign: "center",
  },
  title: {
    color: "#fff", // white text
    fontSize: 48,
    fontWeight: "bold",
    textAlign: "center",
    marginBottom: 60,
  },
  buttonContainer: {
    width: "100%",
    gap: 20,
  },
  button: {
    paddingVertical: 16,
    borderRadius: 12,
    alignItems: "center",
  },
  registerButton: {
    backgroundColor: "#fff",
  },
  loginButton: {
    borderWidth: 2,
    borderColor: "#fff",
  },
  buttonText: {
    color: "#000", // black text for white button
    fontSize: 18,
    fontWeight: "bold",
  },
  recordButton: {
    backgroundColor: '#FFD600',
    position: 'absolute',
  },
  recordButtonContainer: {
    marginTop: 20,
    borderRadius: 16,
    shadowColor: '#FFD700',
    shadowOffset: {
      width: 0,
      height: 4,
    },
    shadowOpacity: 0.3,
    shadowRadius: 8,
    elevation: 8,
  },
  recordButtonGradient: {
    paddingVertical: 20,
    paddingHorizontal: 32,
    borderRadius: 16,
    alignItems: 'center',
    justifyContent: 'center',
    minWidth: 280,
  },
  recordButtonText: {
    color: '#000',
    fontSize: 20,
    fontWeight: 'bold',
    textAlign: 'center',
  },
  loadingText: {
    color: "#fff",
    fontSize: 18,
    textAlign: "center",
  },
});