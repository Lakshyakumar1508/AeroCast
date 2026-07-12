from django.shortcuts import render, redirect
from django.contrib.auth import login, logout
from .forms import SignUpForm, OTPVerificationForm, LoginForm
from .models import CustomUser
from django.core.mail import send_mail
from django.conf import settings
from django.contrib import messages
import random

def generate_otp():
    """Generates a 6-digit random OTP."""
    return str(random.randint(100000, 999999))

def signup_view(request):
    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            # If a user tries to sign up again with the same email before verifying,
            # delete the old inactive account to allow them to restart the process.
            CustomUser.objects.filter(email=form.cleaned_data['email'], is_active=False).delete()

            user = form.save(commit=False)
            otp = generate_otp()
            user.otp = otp
            user.is_active = False  # Deactivate account until OTP verification
            user.save()
            
            # Send OTP email
            subject = 'Your AeroCast Account Verification Code'
            message = f'Hi {user.username},\n\nYour OTP for account verification is: {otp}\n\nThank you,\nThe AeroCast Team'
            try:
                send_mail(subject, message, settings.EMAIL_HOST_USER, [user.email])
                request.session['email_for_otp'] = user.email
                messages.success(request, 'A verification code has been sent to your email.')
                return redirect('verify_otp')
            except Exception as e:
                messages.error(request, f"Failed to send verification email: {e}")
                user.delete() # Delete user if email fails
                
    else:
        form = SignUpForm()
    return render(request, 'users/signup.html', {'form': form})

def verify_otp_view(request):
    email = request.session.get('email_for_otp')
    if not email:
        messages.error(request, "Session expired. Please sign up again.")
        return redirect('signup')

    try:
        user = CustomUser.objects.get(email=email)
    except CustomUser.DoesNotExist:
        messages.error(request, "User not found. Please sign up again.")
        return redirect('signup')

    if request.method == 'POST':
        form = OTPVerificationForm(request.POST)
        if form.is_valid():
            otp_entered = form.cleaned_data['otp']
            
            # DEBUG: Check your terminal to see if the OTPs match
            print(f"DEBUG: OTP Entered by user: '{otp_entered}' | OTP Stored in DB: '{user.otp}'")

            if otp_entered == user.otp:
                user.is_active = True
                user.otp = None  # Clear OTP after verification
                user.save()
                
                if 'email_for_otp' in request.session:
                    del request.session['email_for_otp']
                
                messages.success(request, 'Email verified successfully! You can now log in.')
                return redirect('login')
            else:
                messages.error(request, 'Invalid OTP. Please try again.')
    else:
        form = OTPVerificationForm()
        
    return render(request, 'users/verify_otp.html', {'form': form})


def resend_otp_view(request):
    email = request.session.get('email_for_otp')
    if not email:
        messages.error(request, "Session expired. Please sign up again.")
        return redirect('signup')

    try:
        user = CustomUser.objects.get(email=email)
        
        if user.is_active:
            messages.info(request, "This account is already verified. Please log in.")
            return redirect('login')

        # Generate and save a new OTP
        otp = generate_otp()
        user.otp = otp
        user.save()

        # Send the new OTP via email
        subject = 'Your New AeroCast Verification Code'
        message = f'Hi {user.username},\n\nYour new OTP is: {otp}\n\nThank you,\nThe AeroCast Team'
        send_mail(subject, message, settings.EMAIL_HOST_USER, [user.email])
        
        messages.success(request, 'A new verification code has been sent to your email.')

    except CustomUser.DoesNotExist:
        messages.error(request, "User not found. Please sign up again.")
        return redirect('signup')
    except Exception as e:
        messages.error(request, f"Failed to send email: {e}")

    return redirect('verify_otp')


def login_view(request):
    if request.method == 'POST':
        form = LoginForm(data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect('dashboard')
    else:
        form = LoginForm()
    return render(request, 'users/login.html', {'form': form})

def logout_view(request):
    if request.method == 'POST':
        logout(request)
        return redirect('home')
    return redirect('home')

