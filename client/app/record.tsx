import { CameraView, CameraType, useCameraPermissions, Camera, useMicrophonePermissions, CameraRecordingOptions } from 'expo-camera';
import { Video, ResizeMode } from 'expo-av';
import { useState, useRef, useEffect } from 'react';
import { Button, StyleSheet, Text, TouchableOpacity, View, ScrollView, SafeAreaViewBase, Alert} from 'react-native';
import { useFonts, Inter_400Regular, Inter_600SemiBold, Inter_700Bold } from '@expo-google-fonts/inter';
import { Stack, useRouter } from "expo-router";
import { ProtectedRoute } from "@/components/protected-route";
import { useAuth } from "@/contexts/auth";
import { uploadVideo, getPrompts } from "@/utils/api";

const RecordingDuration = 5; // seconds

export default function App() {
  const router = useRouter();
  const { token } = useAuth();
  
  // Load Inter fonts
  const [fontsLoaded] = useFonts({
    Inter_400Regular,
    Inter_600SemiBold,
    Inter_700Bold,
  });
  
  const [facing, setFacing] = useState<CameraType>('front'); // selfie by default
  const [hasCameraPermission, requestCameraPermission] = useCameraPermissions();
  const [hasAudioPermission, requestAudioPermission] = useMicrophonePermissions();
  const [shouldStartRecording, setShouldStartRecording] = useState(false);

  const cameraRef = useRef<CameraView | null>(null);
  const [isRecording, setIsRecording] = useState(false);
  const [cameraReady, setCameraReady] = useState(false);
  const [recordedVideo, setRecordedVideo] = useState<{uri: string} | null>(null);
  const [recordAttempts, setRecordAttempts] = useState(0);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [availablePromptId, setAvailablePromptId] = useState<string | null>(null);
  const [promptText, setPromptText] = useState<string | null>(null);
  
  const [countdown, setCountdown] = useState<number | null>(null);
  const [timeleft, setTimeleft] = useState<number | null>(null);
  const timeleftIntervalRef = useRef<number | null>(null);
  const [debugFile, setDebugFile] = useState<any>(null);

  // Fetch available prompts on component mount
  useEffect(() => {
    const fetchPrompts = async () => {
      if (token) {
        try {
          const prompts = await getPrompts(token);
          if (prompts && prompts.length > 0) {
            setAvailablePromptId(prompts[0]._id);
            console.log('Using prompt:', prompts[0].title, 'ID:', prompts[0]._id);
            setPromptText(prompts[0].title);
          }
        } catch (error) {
          console.error('Error fetching prompts:', error);
          // Fallback to a basic prompt ID if API fails
          setAvailablePromptId('default-prompt');
        }
      }
    };
    
    fetchPrompts();
  }, [token]);

  // If fonts are not loaded yet
  if (!fontsLoaded) {
    console.log('Fonts not loaded yet...');
    return (
      <View style={styles.loadingContainer}>
        <Text style={styles.loadingText}>Loading fonts...</Text>
      </View>
    );
  }
  
  console.log('Fonts loaded successfully!');

  // If permissions are not loaded yet
  if (!hasCameraPermission || !hasAudioPermission) {
    return (
      <View style={styles.loadingContainer}>
        <Text style={styles.loadingText}>Loading permissions...</Text>
      </View>
    );
  }

  // If prompts are still loading
  if (token && availablePromptId === null) {
    return (
      <View style={styles.loadingContainer}>
        <Text style={styles.loadingText}>Loading prompts...</Text>
      </View>
    );
  }

  // If either permission is not granted, show request buttons
  if (!hasCameraPermission.granted || !hasAudioPermission.granted) {
    return (
      <View style={styles.container}>
        <Text style={styles.message}>
          We need your permission to use the camera and microphone
        </Text>
        {!hasCameraPermission.granted && (
          <Button onPress={requestCameraPermission} title="Grant Camera Permission" />
        )}
        {!hasAudioPermission.granted && (
          <Button onPress={requestAudioPermission} title="Grant Microphone Permission" />
        )}
      </View>
    );
  }

  function onCameraReady() {
    console.log('Camera is now ready');
    setCameraReady(true);
    
    // If user already pressed record button, start recording now
    if (shouldStartRecording) {
        setShouldStartRecording(false);
        startRecording();
    }
    }

  const startRecording = async () => {
    if (!cameraRef.current) {
      console.log('Camera reference is null or undefined');
      return;
    }

    // If camera is not ready yet, wait for it
    if (!cameraReady) {
      console.log('Camera not ready yet, will start recording when ready');
      setShouldStartRecording(true);
      return;
    }

    setIsRecording(true);
    setTimeleft(RecordingDuration);
    // Start interval BEFORE recordAsync
    timeleftIntervalRef.current = setInterval(() => {
      setTimeleft(prev => {
        if (prev && prev > 1) {
          return prev - 1;
        } else {
          if (timeleftIntervalRef.current) clearInterval(timeleftIntervalRef.current);
          return null;
        }
      });
    }, 1000);

    let options: CameraRecordingOptions = {
      maxDuration: RecordingDuration,
    };

    console.log('Starting video recording...');

    try {
      const newVideo = await cameraRef.current.recordAsync(options);
      console.log('Video recorded successfully:', newVideo);
  if (newVideo) setRecordedVideo(newVideo);
      setRecordAttempts(prev => prev + 1);
    } catch (error: any) {
      console.error('Error recording video:', error.message);
    } finally {
      setIsRecording(false);
      if (timeleftIntervalRef.current) clearInterval(timeleftIntervalRef.current);
      setTimeleft(null);
    }
  };


  function stopRecording() {
    if (!cameraRef.current) return;
    cameraRef.current.stopRecording();
    setIsRecording(false);
  }


  function handleReRecord() {
    setRecordedVideo(null);
  }

    const handleRecordPress = () => {
    if (isRecording || countdown !== null) return;
    console.log('Countdown starting - cameraReady:', cameraReady, 'isRecording:', isRecording);
    setCountdown(3);
    setTimeleft(RecordingDuration);
    const interval = setInterval(() => {
      setCountdown(prev => {
        console.log('Countdown tick:', prev, 'cameraReady:', cameraReady);
        if (prev && prev > 1) {
          return prev - 1;
        } else {
          clearInterval(interval);
          setCountdown(null);
          startRecording();
          return null;
        }
      });
    }, 1000);
  };


  async function handleSubmitForFeedback() {
    if (!recordedVideo || !token || !availablePromptId) {
      alert('Please wait for prompts to load before submitting.');
      return;
    }
    
    setIsSubmitting(true);
    try {
      // Create FormData for video upload
      const formData = new FormData();

      // Add video file - detect proper format
      const videoExtension = recordedVideo.uri.split('.').pop()?.toLowerCase();
      const videoType = videoExtension === 'mov' ? 'video/quicktime' : 'video/mp4';
      const fileName = `recording.${videoExtension || 'mp4'}`;

      // Use { uri, type, name } object for React Native
      const fileObj = {
        uri: recordedVideo.uri,
        type: videoType,
        name: fileName,
      };

      formData.append('file', fileObj as any);

      console.log('Video details:', {
        uri: recordedVideo.uri,
        extension: videoExtension,
        type: videoType,
        name: fileName
      });

      // Use the fetched prompt ID
      formData.append('prompt_id', '68x4d50b6c37406201f9f877');
      formData.append('title', 'Practice Recording');

      setDebugFile(fileObj);

      console.log('Using prompt ID:', availablePromptId);

      console.log('Submitting video for feedback:', recordedVideo.uri);

      const result = await uploadVideo(token, formData);
      console.log('Upload successful:', result);

      alert('Video submitted successfully for AI feedback! You can view it in your profile.');

      // Navigate back to main app after successful upload
      router.replace("/");

      // Reset for next recording
      setRecordedVideo(null);
      setRecordAttempts(0);
    } catch (error: any) {
      console.error('Error submitting video:', error.message);
      alert(`Failed to submit video: ${error.message}`);
    } finally {
      setIsSubmitting(false);
    }
  }

  // If we have a recorded video, show the review screen
  if (recordedVideo) {
    return (
      <ProtectedRoute>
        <Stack.Screen options={{ headerBackTitle: "Back" }} />
          <ScrollView style={{flex: 1,}} contentContainerStyle={styles.contentContainer}>
            <Text style={styles.reviewTitle}>Recording Complete!</Text>
            <Text style={styles.reviewSubtitle}>
              Attempt {recordAttempts} of 3
            </Text>
            
            {/* Video preview could go here if needed */}
            <View style={styles.videoPlaceholder}>
              <Video
                  source={{ uri: recordedVideo.uri }}
                  style={styles.videoPlayer}
                  useNativeControls
                  resizeMode={ResizeMode.CONTAIN}
                />
            </View>

            <View style={styles.reviewButtons}>
              {recordAttempts < 3 && (
                <TouchableOpacity 
                  style={[styles.reviewButton, styles.reRecordButton]} 
                  onPress={handleReRecord}
                >
                  <Text style={styles.reRecordButtonText}>
                    Re-record ({3 - recordAttempts} attempts left)
                  </Text>
                </TouchableOpacity>
              )}
              
              <TouchableOpacity 
                style={[styles.reviewButton, styles.submitButton]} 
                onPress={handleSubmitForFeedback}
                disabled={isSubmitting}
              >
                <Text style={styles.submitButtonText}>
                  {isSubmitting ? 'Submitting...' : 'Submit for AI Feedback'}
                </Text>
              </TouchableOpacity>

              <Text style={{color: '#ff0000ff', fontSize: 12, textAlign: 'center', marginTop: 10}}>
                {debugFile ? `Debug Info - File type: ${debugFile.type}, size: ${debugFile.size}` : 'No debug file info available.'}
              </Text>
            </View>
          </ScrollView>
      </ProtectedRoute>
    );
  }

  // Show camera recording interface
  return (
    <ProtectedRoute>
      <Stack.Screen options={{ headerBackTitle: "Back" }} />
      <View style={{position: 'absolute', top: 40, zIndex: 10, width: '100%', alignItems: 'center', justifyContent: 'center'}}>
        <Text style={{color: '#ffffffff', fontSize: 36, fontFamily: 'Inter_700Bold', textAlign: 'center'}}>
          {availablePromptId ? `Prompt: ${promptText}` : 'Loading prompt...'}
        </Text>
      </View>
      <View style={styles.container}>
        <CameraView
          mode="video"
          style={styles.camera}
          facing={facing}
          ref={cameraRef}
          onCameraReady={onCameraReady}
        />
        <View style={styles.buttonContainer}>
          <TouchableOpacity
            style={styles.recordButton}
            onPress={handleRecordPress}
          >
            {isRecording ? (
              <Text style={styles.recordingCountdown}>{timeleft}</Text>
            ) : (
              <View style={[
                styles.recordButtonInner,
                { 
                  backgroundColor: countdown !== null ? '#ff3b30' : (cameraReady ? '#ff3b30' : 'gray'),
                  borderRadius: 32.5,
                  width: 65,
                  height: 65,
                }
              ]} />
            )}
          </TouchableOpacity>
        </View>
        {countdown !== null && (
          <View style={styles.countdownOverlay}>
            <Text style={styles.countdownText}>{countdown}</Text>
          </View>
        )}
      </View>
    </ProtectedRoute>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    justifyContent: 'center',
  },
  contentContainer: {
    paddingBottom: 40,
    flexGrow: 1,            // let it expand
  justifyContent: "center",
  },
  loadingContainer: {
    flex: 1,
    backgroundColor: '#000',
    justifyContent: 'center',
    alignItems: 'center',
  },
  loadingText: {
    color: '#fff',
    fontSize: 18,
    textAlign: 'center',
  },
  message: {
    textAlign: 'center',
    paddingBottom: 10,
  },
  camera: {
    flex: 1,
  },
  buttonContainer: {
    position: 'absolute',
    bottom: 64,
    flexDirection: 'row',
    backgroundColor: 'transparent',
    width: '100%',
    justifyContent: 'space-around',
    paddingHorizontal: 32,
    zIndex: 1,
    elevation: 1,
  },
  button: {
    alignItems: 'center',
    padding: 10,
  },
  recordButton: {
    width: 80,
    height: 80,
    borderRadius: 40,
    borderWidth: 5,
    borderColor: 'white',
    backgroundColor: 'transparent',
    alignSelf: 'center',
    justifyContent: 'center',
    alignItems: 'center',
  },
  recordButtonInner: {
    width: 65,
    height: 65,
    borderRadius: 34,
  },
  text: {
    fontSize: 18,
    fontWeight: 'bold',
    color: 'white',
  },
  timeText: {
    fontSize: 12,
    fontWeight: 'bold',
    color: 'white',
    textAlign: 'center',
  },
  recordingCountdown: {
    fontSize: 28,
    fontWeight: 'bold',
    color: 'white',
    textAlign: 'center',
  },
  // Review screen styles
  reviewContainer: {
    flex: 1,
    backgroundColor: '#000',
    padding: 20,
    justifyContent: 'center',
  },
  reviewTitle: {
    color: '#fff',
    fontSize: 28,
    fontWeight: 'bold',
    textAlign: 'center',
    marginBottom: 8,
  },
  reviewSubtitle: {
    color: '#aaa',
    fontSize: 16,
    textAlign: 'center',
    marginBottom: 40,
  },
  videoPlaceholder: {
    borderRadius: 12,
    alignItems: 'center',
    justifyContent: 'center',
  },
  videoPath: {
    color: '#666',
    fontSize: 12,
  },
  reviewButtons: {
    gap: 16,
  },
  reviewButton: {
    padding: 16,
    borderRadius: 12,
    alignItems: 'center',
  },
  reRecordButton: {
    borderWidth: 2,
    borderColor: '#fff',
    backgroundColor: 'transparent',
  },
  reRecordButtonText: {
    color: '#fff',
    fontSize: 16,
    fontWeight: 'bold',
  },
  submitButton: {
    backgroundColor: '#fff',
  },
  submitButtonText: {
    color: '#000',
    fontSize: 16,
    fontWeight: 'bold',
  },
  countdownOverlay: {
    position: 'absolute',
    top: 0,
    left: 0,
    right: 0,
    bottom: 0,
    backgroundColor: 'rgba(0, 0, 0, 0.7)',
    justifyContent: 'center',
    alignItems: 'center',
    zIndex: 1000,
    elevation: 1000,
  },
  countdownText: {
    fontSize: 96,
    color: '#f00',
  },
  videoPlayer: {
    width: "100%",
    height: 500,
    borderRadius: 12,
  },
});
