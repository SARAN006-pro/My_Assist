import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../core/theme.dart';
import '../services/auth_service.dart';
import 'login_screen.dart';

class SettingsScreen extends StatelessWidget {
  const SettingsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Theme.of(context).brightness == Brightness.dark
          ? AppTheme.darkBg
          : AppTheme.lightBg,
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(24),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text(
                'Settings',
                style: TextStyle(
                  fontSize: 28,
                  fontWeight: FontWeight.bold,
                ),
              ),
              const SizedBox(height: 32),

              // Profile section
              _buildProfileSection(context),

              const SizedBox(height: 32),

              // Account section
              _buildSectionTitle('Account'),
              const SizedBox(height: 16),
              _SettingsTile(
                icon: Icons.person_outline_rounded,
                title: 'Profile',
                subtitle: 'Manage your account details',
                onTap: () {},
              ),
              _SettingsTile(
                icon: Icons.lock_outline_rounded,
                title: 'Privacy & Security',
                subtitle: 'Control your data and permissions',
                onTap: () {},
              ),
              _SettingsTile(
                icon: Icons.sync_rounded,
                title: 'Sync',
                subtitle: 'Cloud synchronization settings',
                onTap: () {},
              ),

              const SizedBox(height: 24),

              // Preferences section
              _buildSectionTitle('Preferences'),
              const SizedBox(height: 16),
              _SettingsTile(
                icon: Icons.palette_outline_rounded,
                title: 'Appearance',
                subtitle: 'Theme, colors, and display',
                onTap: () {},
              ),
              _SettingsTile(
                icon: Icons.mic_outlined,
                title: 'Voice Settings',
                subtitle: 'Wake word, voice type, language',
                onTap: () {},
              ),
              _SettingsTile(
                icon: Icons.notifications_outlined,
                title: 'Notifications',
                subtitle: 'Alerts and reminders',
                onTap: () {},
              ),

              const SizedBox(height: 24),

              // AI Settings section
              _buildSectionTitle('AI Settings'),
              const SizedBox(height: 16),
              _SettingsTile(
                icon: Icons.smart_toy_outlined,
                title: 'Model Selection',
                subtitle: 'Groq (Llama 3.1 8B)',
                onTap: () {},
              ),
              _SettingsTile(
                icon: Icons.speed_outlined,
                title: 'Performance',
                subtitle: 'Speed vs quality balance',
                onTap: () {},
              ),
              _SettingsTile(
                icon: Icons.psychology_outlined,
                title: 'Learning',
                subtitle: 'Personalization and memory',
                onTap: () {},
              ),

              const SizedBox(height: 24),

              // Data section
              _buildSectionTitle('Data & Storage'),
              const SizedBox(height: 16),
              _SettingsTile(
                icon: Icons.folder_outlined,
                title: 'Storage',
                subtitle: '2.4 GB used',
                onTap: () {},
              ),
              _SettingsTile(
                icon: Icons.cloud_outlined,
                title: 'Cloud Backup',
                subtitle: 'Last synced 2 hours ago',
                onTap: () {},
              ),
              _SettingsTile(
                icon: Icons.download_outlined,
                title: 'Export Data',
                subtitle: 'Download your conversations',
                onTap: () {},
              ),

              const SizedBox(height: 24),

              // About section
              _buildSectionTitle('About'),
              const SizedBox(height: 16),
              _SettingsTile(
                icon: Icons.info_outline_rounded,
                title: 'Version',
                subtitle: '1.0.0 (Build 2024.01)',
                onTap: () {},
              ),
              _SettingsTile(
                icon: Icons.description_outlined,
                title: 'Documentation',
                subtitle: 'Learn how to use JARVIS',
                onTap: () {},
              ),
              _SettingsTile(
                icon: Icons.bug_report_outlined,
                title: 'Report Issue',
                subtitle: 'Help us improve',
                onTap: () {},
              ),

              const SizedBox(height: 32),

              // Logout button
              Center(
                child: TextButton.icon(
                  onPressed: () async {
                    final auth = context.read<AuthService>();
                    await auth.logout();
                    if (context.mounted) {
                      Navigator.of(context).pushAndRemoveUntil(
                        MaterialPageRoute(builder: (_) => const LoginScreen()),
                        (_) => false,
                      );
                    }
                  },
                  icon: const Icon(Icons.logout_rounded, color: Colors.red),
                  label: const Text('Sign Out',
                      style: TextStyle(color: Colors.red)),
                ),
              ),

              const SizedBox(height: 32),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildSectionTitle(String title) {
    return Text(
      title,
      style: TextStyle(
        fontSize: 14,
        fontWeight: FontWeight.w600,
        color: Colors.white.withOpacity(0.5),
        letterSpacing: 1,
      ),
    );
  }

  Widget _buildProfileSection(BuildContext context) {
    final auth = context.watch<AuthService>();
    final name = auth.user?.name ?? 'User';
    final email = auth.user?.email ?? '';

    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        gradient: LinearGradient(
          colors: [
            AppTheme.primaryBlue.withOpacity(0.15),
            AppTheme.accentCyan.withOpacity(0.05),
          ],
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
        ),
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: AppTheme.primaryBlue.withOpacity(0.2)),
      ),
      child: Row(
        children: [
          Container(
            width: 64,
            height: 64,
            decoration: const BoxDecoration(
              shape: BoxShape.circle,
              gradient: AppTheme.primaryGradient,
            ),
            child: Center(
              child: Text(
                name.isNotEmpty ? name[0].toUpperCase() : 'U',
                style: const TextStyle(
                  color: Colors.black87,
                  fontSize: 28,
                  fontWeight: FontWeight.bold,
                ),
              ),
            ),
          ),
          const SizedBox(width: 16),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(name,
                    style: const TextStyle(
                        fontSize: 20, fontWeight: FontWeight.w600)),
                const SizedBox(height: 4),
                Text(email,
                    style: TextStyle(
                        color: Colors.white.withOpacity(0.5), fontSize: 13)),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _SettingsTile extends StatelessWidget {
  final IconData icon;
  final String title;
  final String subtitle;
  final VoidCallback onTap;

  const _SettingsTile({
    required this.icon,
    required this.title,
    required this.subtitle,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      decoration: BoxDecoration(
        color: Theme.of(context).brightness == Brightness.dark
            ? AppTheme.darkCard.withOpacity(0.5)
            : Colors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(
          color: Colors.white.withOpacity(0.05),
        ),
      ),
      child: ListTile(
        onTap: onTap,
        contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
        leading: Container(
          width: 44,
          height: 44,
          decoration: BoxDecoration(
            color: AppTheme.primaryBlue.withOpacity(0.1),
            borderRadius: BorderRadius.circular(12),
          ),
          child: Icon(
            icon,
            color: AppTheme.primaryBlue.withOpacity(0.8),
          ),
        ),
        title: Text(
          title,
          style: const TextStyle(
            fontWeight: FontWeight.w500,
            fontSize: 15,
          ),
        ),
        subtitle: Text(
          subtitle,
          style: TextStyle(
            color: Colors.white.withOpacity(0.4),
            fontSize: 13,
          ),
        ),
        trailing: Icon(
          Icons.chevron_right_rounded,
          color: Colors.white.withOpacity(0.3),
        ),
      ),
    );
  }
}
