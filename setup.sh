#!/usr/bin/env bash

set -e  # exit on error

echo "Checking for Homebrew..."

if ! command -v brew &> /dev/null
then
    echo "Homebrew not found. Installing..."
    /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
    
    if [[ $(uname -m) == "arm64" ]]; then
        echo 'eval "$(/opt/homebrew/bin/brew shellenv)"' >> ~/.zprofile
        eval "$(/opt/homebrew/bin/brew shellenv)"
    else
        echo 'eval "$(/usr/local/bin/brew shellenv)"' >> ~/.zprofile
        eval "$(/usr/local/bin/brew shellenv)"
    fi
fi

echo "Updating Homebrew..."
brew update

echo "Installing Node.js (includes npm)..."
brew install node

echo "Verifying installation..."
node -v
npm -v

echo "Installing claude-code globally..."
brew install --cask claude-code

echo "Setup complete!"