import { Injectable } from '@angular/core';
import { UserInfo } from './models/oauth.model';

@Injectable({
  providedIn: 'root'
})
export class UserInfoService {
  private readonly STORAGE_KEY = 'user_info';

  private userInfo: UserInfo | null = null;

  constructor() {
    this.loadFromStorage();
  }

  setUserInfo(username: string,firstName: string,lastName: string,groups: string[]): void {
    this.userInfo = {username,firstName,lastName,groups};
    this.saveToStorage();
  }

  getUserInfo(): UserInfo | null {
    if (!this.userInfo) { this.loadFromStorage(); }
    return this.userInfo;
  }

  clearUserInfo(): void {
    this.userInfo = null;
    try {
      if (typeof window !== 'undefined' && typeof sessionStorage !== 'undefined') {
        sessionStorage.removeItem(this.STORAGE_KEY);
        console.log('[UserInfoService] User info cleared from storage');
      }
    } catch (error) {
      console.error('[UserInfoService] Error clearing user info from storage:', error);
    }
  }

  private saveToStorage(): void {
    try {
      if (this.userInfo && typeof window !== 'undefined' && typeof sessionStorage !== 'undefined') {
        sessionStorage.setItem(this.STORAGE_KEY, JSON.stringify(this.userInfo));
        console.log('[UserInfoService] User info saved to storage');
      }
    } catch (error) {
      console.error('[UserInfoService] Error saving user info to storage:', error);
    }
  }

  private loadFromStorage(): void {
    try {
      if (typeof window !== 'undefined' && typeof sessionStorage !== 'undefined') {
        const storedData = sessionStorage.getItem(this.STORAGE_KEY);
        if (storedData) {
          this.userInfo = JSON.parse(storedData);
          console.log('[UserInfoService] User info loaded from storage');
        }
      }
    } catch (error) {
      console.error('[UserInfoService] Error loading user info from storage:', error);
      this.userInfo = null;
    }
  }
}
